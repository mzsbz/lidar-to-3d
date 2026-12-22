#!/usr/bin/env node
// The issue-intake gate: the one sanctioned route by which a new GitHub issue
// enters this repository's backlog (`openspec/specs/meta-issue-intake`).
//
// The gate exists because advisory prose does not stop a mid-budget rail run
// from filing a duplicate. So the defining behaviour here is refusal, with a
// distinct exit status per refusal class so an unattended caller can branch on
// WHY without parsing prose:
//
//   0  created, commented, or dry run completed
//   1  usage error, unreadable body file, missing/malformed .raise.json,
//      or a failed `gh` / `gh-axi` invocation
//   2  refused: a surfaced candidate was not acknowledged, or a --checked
//      reason was empty
//   3  refused: the title normalizes onto an open issue's — unconditional,
//      not clearable by --checked
//   4  refused: the label set is not exactly one kind plus one area
//   5  refused: the title or body is not readable by a person — the title
//      carries code (a backtick, a path, a file extension, a conventional-
//      commit prefix, a camelCase, snake_case or kebab-case identifier), is a
//      single token, or is too long; or the body does not open with a
//      `## Summary` section
//
// Usage:
//   node scripts/raise-issue.mjs --title <t> --body-file <p> --label <l>... \
//        [--checked <n>:"<reason>"]... [--dry-run]
//   node scripts/raise-issue.mjs --comment-on <n> --body-file <p> [--dry-run]
//   node scripts/raise-issue.mjs --help
//
// The read/mutate CLI split is the established one and is not interchangeable:
// raw `gh` reads the backlog (it is the only one with JSON output), `gh-axi`
// performs every mutation. Both are invoked through `execFileSync` with an
// argument array — never a shell string.

import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const MANIFEST_NAME = 'harness.manifest.json';
const CONFIG_NAME = '.raise.json';

const EXIT = { ok: 0, usage: 1, unacknowledged: 2, duplicate: 3, labels: 4, readability: 5 };

const USAGE = `usage:
  raise-issue.mjs --title <t> --body-file <p> --label <kind> --label <area> [--checked <n>:"<reason>"]... [--dry-run]
  raise-issue.mjs --comment-on <n> --body-file <p> [--dry-run]
  raise-issue.mjs --help

exit codes: 0 done · 1 usage/CLI failure · 2 unacknowledged candidate
            3 normalized-title duplicate (unconditional) · 4 invalid label set
            5 unreadable title or body (code in the title, or no leading ## Summary)`;

/** Thrown for every exit that is not a completed action. */
class Refusal extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

// ---------------------------------------------------------------------------
// Config

/** Nearest ancestor of this script's directory holding the harness manifest.
 *  Same walk `harness-sync.mjs` uses, so a synced script reading a
 *  scaffold config needs no new path convention: it works in a consumer
 *  (scripts/ -> repo root) and in the harness repo (template/scripts/ ->
 *  template/) alike. */
function findRoot() {
  let dir = dirname(fileURLToPath(import.meta.url));
  for (;;) {
    if (existsSync(join(dir, MANIFEST_NAME))) return dir;
    const parent = dirname(dir);
    if (parent === dir) throw new Refusal(EXIT.usage, `no ${MANIFEST_NAME} found above ${import.meta.url}`);
    dir = parent;
  }
}

/** The project's label taxonomy. Absent or malformed is a loud failure, never
 *  a silent acceptance of whatever labels the caller passed. */
function loadConfig(root) {
  const path = join(root, CONFIG_NAME);
  if (!existsSync(path)) {
    throw new Refusal(EXIT.usage, `${CONFIG_NAME} not found at ${path} — the label taxonomy is required`);
  }
  let cfg;
  try {
    cfg = JSON.parse(readFileSync(path, 'utf8'));
  } catch (err) {
    throw new Refusal(EXIT.usage, `${path} is not valid JSON: ${err.message}`);
  }
  for (const key of ['kind', 'area', 'excludeLabels']) {
    if (!Array.isArray(cfg[key])) throw new Refusal(EXIT.usage, `${path}: \`${key}\` must be an array of label names`);
  }
  if (typeof cfg.surfaceThreshold !== 'number' || Number.isNaN(cfg.surfaceThreshold)) {
    throw new Refusal(EXIT.usage, `${path}: \`surfaceThreshold\` must be a number`);
  }
  if (cfg.kind.length === 0 || cfg.area.length === 0) {
    throw new Refusal(EXIT.usage, `${path}: \`kind\` and \`area\` must each name at least one label`);
  }
  return cfg;
}

// ---------------------------------------------------------------------------
// Normalization and scoring

/** The duplicate-identity rule, in four mechanical steps and no others:
 *  strip one leading conventional-commit prefix, lowercase, collapse internal
 *  whitespace, trim edges and trailing sentence punctuation. Deliberately
 *  shallow — no stemming, no synonyms, no edit distance — because it is the
 *  one rule that refuses unconditionally, so it has to stay auditable by
 *  reading it. Two titles are the same issue only when these forms are
 *  byte-equal. */
export function normalizeTitle(title) {
  return String(title)
    .replace(/^[A-Za-z]+(?:\([^)]*\))?:\s+/, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/[.!?]+$/, '')
    .trim();
}

const STOPWORDS = new Set([
  'the', 'and', 'but', 'for', 'with', 'from', 'its', 'it', 'is', 'are', 'was', 'were', 'be', 'been',
  'that', 'this', 'these', 'those', 'not', 'does', 'did', 'when', 'then', 'than', 'into', 'out',
  'over', 'under', 'after', 'before', 'while', 'our', 'you', 'your', 'any', 'all', 'has', 'have',
  'had', 'can', 'will', 'should', 'would', 'there', 'their', 'they', 'them', 'now', 'per',
]);

/** Significant words of a normalized title, deduplicated and order-free. */
function tokens(normalized) {
  return new Set(
    normalized
      .split(/[^a-z0-9]+/)
      .filter((w) => w.length >= 3 && !STOPWORDS.has(w)),
  );
}

/** Dice coefficient over those token sets: 0 when nothing is shared, 1 when the
 *  vocabularies are identical. Computed locally over one fetched listing rather
 *  than delegated to the search ranker, so a refusal is reproducible in review
 *  and assertable in a test against a fixed listing. */
export function similarity(a, b) {
  const A = tokens(a);
  const B = tokens(b);
  if (A.size === 0 || B.size === 0) return 0;
  let shared = 0;
  for (const w of A) if (B.has(w)) shared += 1;
  return (2 * shared) / (A.size + B.size);
}

// ---------------------------------------------------------------------------
// The backlog read

function fetchOpenIssues() {
  let raw;
  try {
    raw = execFileSync(
      'gh',
      ['issue', 'list', '--state', 'open', '--limit', '500', '--json', 'number,title,labels,body'],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] },
    );
  } catch (err) {
    throw new Refusal(EXIT.usage, `gh issue list failed: ${err.stderr?.toString().trim() || err.message}`);
  }
  let listing;
  try {
    listing = JSON.parse(raw);
  } catch (err) {
    throw new Refusal(EXIT.usage, `gh issue list did not return JSON: ${err.message}`);
  }
  if (!Array.isArray(listing)) throw new Refusal(EXIT.usage, 'gh issue list did not return an array');
  return listing.map((i) => ({
    number: i.number,
    title: i.title ?? '',
    labels: (i.labels ?? []).map((l) => (typeof l === 'string' ? l : l.name)),
  }));
}

// ---------------------------------------------------------------------------
// Readability

/** Longest title the gate accepts. GitHub's list views cut a title around
 *  seventy characters; the cap is generous so the code-shaped clauses below do
 *  the work, and only a title that has stopped being a sentence trips it. */
export const TITLE_MAX_LENGTH = 100;

/** The readability rule, as mechanical clauses a reviewer can audit by reading
 *  them. The gate cannot judge prose; it can refuse the tells that a title was
 *  written in code vocabulary rather than for a person. Each clause names what
 *  it caught so the caller knows what to rewrite. */
const TITLE_CLAUSES = [
  ['contains a backtick', /`/],
  ['contains a path-like token (a slash between non-space characters)', /\S\/\S/],
  ['contains a file extension', /\S\.(?:[cm]?[jt]sx?|json|ya?ml|md|mdx|sh|css|html?|toml|lock)\b/],
  ['starts with a conventional-commit prefix', /^[a-z]+(?:\([^)]*\))?:\s/],
  ['contains a camelCase identifier', /\b[a-z]+[A-Z][A-Za-z]*\b/],
  ['contains a snake_case identifier', /\w_\w/],
  // A date (`2026-09-14`) or a version-like run of digits is plain language,
  // so a token must carry a letter to count as a slug.
  ['contains a kebab-case slug (a token with letters and two or more hyphens)', /(?=\S*[A-Za-z])\S+-\S+-\S+/],
  ['is a single token — a title is a sentence, not a name', /^\S+$/],
];

/** Every way the title fails the rule, empty when it passes. */
export function titleViolations(title) {
  const t = String(title).trim();
  const found = TITLE_CLAUSES.filter(([, re]) => re.test(t)).map(([what]) => what);
  if (t.length > TITLE_MAX_LENGTH) found.push(`is ${t.length} characters; the cap is ${TITLE_MAX_LENGTH}`);
  return found;
}

/** The body opens with a \`## Summary\` section that has content: the first
 *  heading is exactly that one, at most one non-blank line may precede it (a
 *  tracking issue's \`Tracking issue for change …\` line, a provenance line),
 *  and at least one non-blank line follows before the next heading or the end.
 *  Returns the reason it fails, or null. */
export function bodyViolation(body) {
  const lines = String(body).split(/\r?\n/);
  const at = lines.findIndex((l) => /^#{1,6}\s/.test(l));
  if (at === -1) return 'the body has no `## Summary` section — it must be the first heading';
  if (lines[at].trim() !== '## Summary') return `the first heading is \`${lines[at].trim()}\`; it must be \`## Summary\``;
  const preamble = lines.slice(0, at).filter((l) => l.trim() !== '');
  if (preamble.length > 1) return `${preamble.length} lines precede \`## Summary\`; at most one may`;
  const content = [];
  for (const l of lines.slice(at + 1)) {
    if (/^#{1,6}\s/.test(l)) break;
    if (l.trim() !== '') content.push(l);
  }
  if (content.length === 0) return 'the `## Summary` section is empty';
  return null;
}

function checkReadability(title, body) {
  const lines = titleViolations(title).map((v) => `  title ${v}`);
  const b = bodyViolation(body);
  if (b) lines.push(`  body: ${b}`);
  if (lines.length) {
    throw new Refusal(
      EXIT.readability,
      'an issue is written for a person: a plain-language title with no code in it, and a body that opens with a `## Summary` section in plain words.\n'
        + `${lines.join('\n')}\n  Rewrite and re-run; the rule is mechanical and listed in --help.`,
    );
  }
}

// ---------------------------------------------------------------------------
// The checks

function checkLabels(labels, cfg) {
  const kinds = labels.filter((l) => cfg.kind.includes(l));
  const areas = labels.filter((l) => cfg.area.includes(l));
  const unknown = labels.filter((l) => !cfg.kind.includes(l) && !cfg.area.includes(l));
  if (unknown.length) {
    throw new Refusal(EXIT.labels, `label(s) outside the taxonomy: ${unknown.join(', ')}\n  kind: ${cfg.kind.join(', ')}\n  area: ${cfg.area.join(', ')}`);
  }
  if (kinds.length !== 1 || areas.length !== 1) {
    throw new Refusal(
      EXIT.labels,
      `a filing carries exactly one kind and one area label; got kind [${kinds.join(', ')}] area [${areas.join(', ')}]\n  kind: ${cfg.kind.join(', ')}\n  area: ${cfg.area.join(', ')}`,
    );
  }
}

/** Excluded labels hide an issue from *surfacing* (it is not backlog, so it is
 *  not a near miss worth acknowledging) but never from the unconditional
 *  duplicate check below — refusing is the recoverable direction. */
function surfaceCandidates(title, issues, cfg) {
  const normalized = normalizeTitle(title);
  return issues
    .filter((i) => !i.labels.some((l) => cfg.excludeLabels.includes(l)))
    .map((i) => ({ ...i, score: similarity(normalized, normalizeTitle(i.title)) }))
    .filter((i) => i.score > cfg.surfaceThreshold)
    .sort((a, b) => b.score - a.score || a.number - b.number);
}

function checkDuplicate(title, issues) {
  const normalized = normalizeTitle(title);
  const hit = issues.find((i) => normalizeTitle(i.title) === normalized);
  if (hit) {
    throw new Refusal(
      EXIT.duplicate,
      `#${hit.number} already carries this title once normalized — nothing clears this refusal.\n`
        + `  filing:  ${normalized}\n  open #${hit.number}: ${normalizeTitle(hit.title)}\n`
        + '  If the new report adds something, append it with --comment-on '
        + `${hit.number} instead.`,
    );
  }
}

function checkAcknowledged(candidates, checked) {
  const byNumber = new Map(checked.map((c) => [c.number, c]));
  const surfacedNumbers = new Set(candidates.map((c) => c.number));

  for (const c of checked) {
    if (!surfacedNumbers.has(c.number)) {
      console.log(`raise-issue: --checked #${c.number} was never surfaced — it satisfies nothing`);
    }
  }
  const missing = candidates.filter((c) => !byNumber.has(c.number));
  const empty = candidates.filter((c) => byNumber.has(c.number) && byNumber.get(c.number).reason === '');
  if (missing.length || empty.length) {
    const lines = [];
    if (missing.length) lines.push(`  unacknowledged: ${missing.map((c) => `#${c.number}`).join(', ')}`);
    if (empty.length) lines.push(`  acknowledged with an empty reason: ${empty.map((c) => `#${c.number}`).join(', ')}`);
    throw new Refusal(
      EXIT.unacknowledged,
      `every surfaced candidate needs --checked <number>:"<reason>" with a non-empty reason.\n${lines.join('\n')}`,
    );
  }
  for (const c of candidates) {
    console.log(`raise-issue: checked  #${c.number} — ${byNumber.get(c.number).reason}`);
  }
}

// ---------------------------------------------------------------------------
// The mutations

function ghAxi(args, what) {
  try {
    return execFileSync('npx', ['-y', 'gh-axi', ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
  } catch (err) {
    throw new Refusal(EXIT.usage, `${what} failed: ${err.stderr?.toString().trim() || err.message}`);
  }
}

/** gh-axi answers a create with the issue URL; the trailing path segment is the
 *  number the caller needs to record. */
function parseIssueNumber(output) {
  const url = output.match(/\/issues\/(\d+)/);
  if (url) return Number(url[1]);
  const bare = [...output.matchAll(/#?(\d+)/g)].pop();
  return bare ? Number(bare[1]) : null;
}

// ---------------------------------------------------------------------------
// Argv

function parseArgs(argv) {
  const args = { labels: [], checked: [], dryRun: false, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') args.help = true;
    else if (a === '--dry-run') args.dryRun = true;
    else if (a === '--title') args.title = argv[++i];
    else if (a === '--body-file') args.bodyFile = argv[++i];
    else if (a === '--comment-on') args.commentOn = argv[++i];
    else if (a === '--label') args.labels.push(argv[++i]);
    else if (a === '--checked') args.checked.push(argv[++i]);
    else throw new Refusal(EXIT.usage, `unknown argument \`${a}\`\n${USAGE}`);
  }
  return args;
}

/** `<number>:<reason>` — the number alone would be satisfiable by a loop, so
 *  the reason is required and lands in the output for a reviewer to read. */
function parseChecked(raw) {
  return raw.map((entry) => {
    const at = String(entry).indexOf(':');
    if (at < 1) throw new Refusal(EXIT.usage, `--checked expects <number>:"<reason>", got \`${entry}\``);
    const number = Number(String(entry).slice(0, at));
    if (!Number.isInteger(number)) throw new Refusal(EXIT.usage, `--checked expects <number>:"<reason>", got \`${entry}\``);
    return { number, reason: String(entry).slice(at + 1).trim() };
  });
}

function readBody(path) {
  if (!path) throw new Refusal(EXIT.usage, `--body-file is required\n${USAGE}`);
  try {
    return readFileSync(path, 'utf8');
  } catch (err) {
    throw new Refusal(EXIT.usage, `cannot read --body-file ${path}: ${err.message}`);
  }
}

// ---------------------------------------------------------------------------

export function main(argv) {
  const args = parseArgs(argv);
  if (args.help) {
    console.log(USAGE);
    return EXIT.ok;
  }

  const cfg = loadConfig(findRoot());

  // --- comment mode: nothing new enters the backlog, so neither intake
  // refusal applies.
  if (args.commentOn !== undefined) {
    if (args.title !== undefined || args.labels.length) {
      throw new Refusal(EXIT.usage, '--comment-on appends to an existing issue; it takes neither --title nor --label');
    }
    const number = Number(args.commentOn);
    if (!Number.isInteger(number) || number <= 0) {
      throw new Refusal(EXIT.usage, `--comment-on expects an issue number, got \`${args.commentOn}\``);
    }
    readBody(args.bodyFile);
    if (args.dryRun) {
      console.log(`raise-issue: dry run — would comment on #${number} with ${args.bodyFile}`);
      return EXIT.ok;
    }
    ghAxi(['issue', 'comment', String(number), '--body-file', args.bodyFile], 'gh-axi issue comment');
    console.log(`raise-issue: commented on #${number}`);
    return EXIT.ok;
  }

  // --- create mode.
  if (!args.title) throw new Refusal(EXIT.usage, `--title is required\n${USAGE}`);
  const body = readBody(args.bodyFile);
  const checked = parseChecked(args.checked);

  // Local validation before the network read: a bad label set and an
  // unreadable title or body are knowable without asking GitHub anything.
  checkLabels(args.labels, cfg);
  checkReadability(args.title, body);

  const issues = fetchOpenIssues();
  checkDuplicate(args.title, issues);

  const candidates = surfaceCandidates(args.title, issues, cfg);
  for (const c of candidates) {
    const labels = c.labels.length ? c.labels.join(', ') : 'unlabeled';
    console.log(`raise-issue: candidate #${c.number} [${labels}] ${c.title}`);
  }
  if (candidates.length === 0) console.log('raise-issue: no candidates surfaced against the open backlog');

  checkAcknowledged(candidates, checked);

  if (args.dryRun) {
    console.log(`raise-issue: dry run — would create "${args.title}" with labels ${args.labels.join(', ')}`);
    return EXIT.ok;
  }
  const out = ghAxi(
    ['issue', 'create', '--title', args.title, '--body-file', args.bodyFile, ...args.labels.flatMap((l) => ['--label', l])],
    'gh-axi issue create',
  );
  const number = parseIssueNumber(out);
  console.log(number ? `raise-issue: created #${number}` : `raise-issue: created — ${out.trim()}`);
  return EXIT.ok;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (err) {
    if (err instanceof Refusal) {
      console.error(`raise-issue: ${err.message}`);
      process.exitCode = err.code;
    } else {
      console.error(`raise-issue: ${err.message}`);
      process.exitCode = EXIT.usage;
    }
  }
}
