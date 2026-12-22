#!/usr/bin/env node
// Rails check: every arc record's header block must be mechanically parseable.
//
// This is the runnable half of `meta-docs-organization > arc.md carries
// machine-readable status`, which requires each `docs/arcs/{open,closed}/*/arc.md`
// to open with a `key: value` block whose first line is `status:` followed by a
// bare vocabulary token. `docs/arcs/README.md` claimed the header "is greppable
// by tooling" while nothing in the repo parsed it; the weekly report and the
// weekly hygiene sweep both read the field through an LLM reading prose, and the
// malformed-header class recurred across four consecutive sweeps.
//
// The check is deliberately scoped to header SHAPE, never body content: whether
// an arc's working state below the header is accurate or current stays a
// human-review property, the same scope discipline `check-spec-purpose.mjs`
// states for itself.
//
// The rules, each one a field the weekly report reads and can therefore get
// silently wrong:
//
//   - line 1 is exactly `status: <token>`, `<token>` one bare word from
//     `exploring | mapped | filling | parked | closed` — no title above it, no
//     bold, no parenthetical qualifier, no trailing prose;
//   - the header block runs from line 1 to the first blank line, and every line
//     in it is a `key: value` pair;
//   - `opened:` is present and an ISO `YYYY-MM-DD` date;
//   - an arc under `docs/arcs/closed/` carries `status: closed` and an ISO-dated
//     `closed:` field;
//   - `amendments:`, when present, is an integer.
//
// Keys beyond these are permitted — the spec's mandated fields are a minimum,
// not a closed set, so `disposition: graduated` is information rather than a
// violation. `map:` is left unchecked: whether its path resolves is a different
// question from header shape.
//
// Exit 1 with one `file:line: reason` diagnostic per offender; exit 0 when clean.
//
// Usage:
//   node scripts/check-arc-status.mjs           # this repo
//   node scripts/check-arc-status.mjs <root>    # an alternate tree (tests)

import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const DEFAULT_ROOT = fileURLToPath(new URL('..', import.meta.url));

/** The status vocabulary, per `docs/arcs/README.md` "Status vocabulary". */
const VOCABULARY = ['exploring', 'mapped', 'filling', 'parked', 'closed'];

/** Line 1's required shape: `status:` then exactly one bare token, nothing else. */
const STATUS_LINE_RE = /^status: (\S+)$/;

/** A header line: `key: value`, key a bare identifier, value non-empty. */
const HEADER_LINE_RE = /^([A-Za-z][A-Za-z0-9_-]*):[ \t]+(.*\S)[ \t]*$/;

/** An ISO date's SHAPE. Shape alone is not validity — see `isIsoDate`. */
const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

/** An integer, and nothing else on the line. */
const INTEGER_RE = /^\d+$/;

/**
 * A real ISO `YYYY-MM-DD` calendar date. The shape regex alone accepts
 * `2026-02-30` and `2026-13-01`, which would hand the weekly report a date that
 * does not exist, so the components are round-tripped through `Date.UTC` and
 * required to survive unchanged — that rejects out-of-range months and
 * overflowing days while still accepting real leap days like `2028-02-29`.
 */
function isIsoDate(value) {
  if (!ISO_DATE_RE.test(value)) return false;
  const [y, m, d] = value.split('-').map(Number);
  if (m < 1 || m > 12 || d < 1 || d > 31) return false;
  const dt = new Date(Date.UTC(y, m - 1, d));
  return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d;
}

/**
 * Parse the header block: lines 1..first blank line. Returns
 * `{ lines, fields, duplicates }` where `lines` are the raw block lines,
 * `fields` maps each parsed key to `{ value, line }` (1-based), and
 * `duplicates` lists every repeat occurrence as `{ key, line }`. Lines that are
 * not `key: value` are absent from `fields` and reported separately.
 *
 * Repeats are collected rather than silently dropped: a second `status:` line is
 * itself `key: value`-shaped, so the block-shape check passes it, and keeping
 * only the first occurrence would let arbitrary prose ride along under a
 * mandated key's name. A repeated key also has no single answer, which is
 * precisely what a mechanically-parseable block cannot afford.
 */
function headerBlock(lines) {
  const block = [];
  for (const line of lines) {
    if (line.trim() === '') break;
    block.push(line);
  }
  const fields = new Map();
  const duplicates = [];
  block.forEach((line, i) => {
    const m = HEADER_LINE_RE.exec(line);
    if (!m) return;
    if (fields.has(m[1])) duplicates.push({ key: m[1], line: i + 1 });
    else fields.set(m[1], { value: m[2], line: i + 1 });
  });
  return { lines: block, fields, duplicates };
}

/**
 * Every violation in one arc record, as `{ line, reason }`. `isClosedDir` says
 * whether the file sits under `docs/arcs/closed/`.
 */
export function arcViolations(text, isClosedDir) {
  const lines = text.split(/\r?\n/);
  const violations = [];

  if (lines.length === 0 || lines.every((l) => l.trim() === '')) {
    return [{ line: 1, reason: 'file is empty; line 1 must be `status: <token>`' }];
  }

  // --- Line 1: `status: <bare token>` ---------------------------------------
  const first = lines[0];
  const statusMatch = STATUS_LINE_RE.exec(first);
  let status = null;
  if (!statusMatch) {
    if (/^status:/.test(first)) {
      violations.push({
        line: 1,
        reason:
          '`status:` value must be a single bare vocabulary token with nothing ' +
          `after it — found \`${first.slice('status:'.length).trim()}\`; move the ` +
          'narrative into the file body',
      });
    } else {
      violations.push({
        line: 1,
        reason:
          'line 1 must be `status: <token>` — no title, heading, or prose may ' +
          `precede the header block; found \`${first.trim()}\``,
      });
    }
  } else if (!VOCABULARY.includes(statusMatch[1])) {
    violations.push({
      line: 1,
      reason:
        `\`status:\` value \`${statusMatch[1]}\` is not one of ` +
        `${VOCABULARY.join(' | ')}`,
    });
  } else {
    status = statusMatch[1];
  }

  // --- The block: every line a `key: value` pair, each key at most once -------
  const { lines: block, fields, duplicates } = headerBlock(lines);
  block.forEach((line, i) => {
    if (i === 0) return; // line 1 is diagnosed above on its own terms.
    if (!HEADER_LINE_RE.test(line)) {
      violations.push({
        line: i + 1,
        reason:
          'header block line is not a `key: value` pair — the block runs to the ' +
          `first blank line, so prose belongs below it; found \`${line.trim()}\``,
      });
    }
  });
  for (const dup of duplicates) {
    violations.push({
      line: dup.line,
      reason:
        `header block repeats the key \`${dup.key}:\` — each key may appear at ` +
        'most once, so the block has one unambiguous value per field',
    });
  }

  // --- `opened:` -------------------------------------------------------------
  const opened = fields.get('opened');
  if (!opened) {
    violations.push({ line: 1, reason: 'header block has no `opened:` field' });
  } else if (!isIsoDate(opened.value)) {
    violations.push({
      line: opened.line,
      reason: `\`opened:\` must be a real ISO YYYY-MM-DD date — found \`${opened.value}\``,
    });
  }

  // --- Status and directory must agree, in BOTH directions -------------------
  if (isClosedDir) {
    if (status !== null && status !== 'closed') {
      violations.push({
        line: 1,
        reason:
          `arc is under docs/arcs/closed/ but its \`status:\` is \`${status}\` — ` +
          'a closed directory with an unclosed status is an incomplete close',
      });
    }
    const closed = fields.get('closed');
    if (!closed) {
      violations.push({
        line: 1,
        reason: 'arc is under docs/arcs/closed/ but has no `closed:` field',
      });
    } else if (!isIsoDate(closed.value)) {
      violations.push({
        line: closed.line,
        reason: `\`closed:\` must be a real ISO YYYY-MM-DD date — found \`${closed.value}\``,
      });
    }
  } else if (status === 'closed') {
    violations.push({
      line: 1,
      reason:
        'arc is under docs/arcs/open/ but its `status:` is `closed` — a closed ' +
        "effort's directory moves to docs/arcs/closed/<close-date>-<name>/",
    });
  }

  // --- `amendments:`, when present, is an integer ----------------------------
  const amendments = fields.get('amendments');
  if (amendments && !INTEGER_RE.test(amendments.value)) {
    violations.push({
      line: amendments.line,
      reason: `\`amendments:\` must be an integer — found \`${amendments.value}\``,
    });
  }

  return violations;
}

/** Every `<root>/docs/arcs/{open,closed}/*​/arc.md`, sorted. */
function arcFiles(root) {
  const files = [];
  for (const state of ['open', 'closed']) {
    const stateDir = join(root, 'docs', 'arcs', state);
    if (!existsSync(stateDir)) continue;
    for (const ent of readdirSync(stateDir, { withFileTypes: true })) {
      if (!ent.isDirectory()) continue;
      const arc = join(stateDir, ent.name, 'arc.md');
      if (existsSync(arc)) files.push({ abs: arc, isClosedDir: state === 'closed' });
    }
  }
  return files.sort((a, b) => (a.abs < b.abs ? -1 : a.abs > b.abs ? 1 : 0));
}

function main() {
  const root = process.argv[2] ? process.argv[2] : DEFAULT_ROOT;
  const files = arcFiles(root);
  if (files.length === 0) {
    console.log('check-arc-status: no arc records found — OK');
    process.exit(0);
  }

  const offenders = [];
  for (const { abs, isClosedDir } of files) {
    const rel = relative(root, abs).replace(/\\/g, '/');
    for (const v of arcViolations(readFileSync(abs, 'utf8'), isClosedDir)) {
      offenders.push({ file: rel, ...v });
    }
  }

  if (offenders.length === 0) {
    console.log(
      `check-arc-status: ${files.length} arc record(s) — every header block is parseable. OK`,
    );
    process.exit(0);
  }

  console.error(`check-arc-status: ${offenders.length} malformed arc header field(s):\n`);
  for (const o of offenders) {
    console.error(`  ${o.file}:${o.line}: ${o.reason}`);
  }
  console.error(
    '\nEach arc.md opens with a `key: value` block running to the first blank ' +
      'line, whose first line is `status: <token>` with one bare word from ' +
      `${VOCABULARY.join(' | ')}. Close narrative, dispositions, and build ` +
      'history belong in the file body below the block. The rule is stated in ' +
      'docs/arcs/README.md and specified in openspec/specs/meta-docs-organization.',
  );
  process.exit(1);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) main();
