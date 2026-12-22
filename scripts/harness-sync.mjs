#!/usr/bin/env node
// harness-sync: fence-aware sync between this project and its harness repo
// (opsx-rails). Four verbs:
//
//   init <dir> [--name <project>] [--repo <url>] [--ref <ref>] [--force]
//     Scaffold a new project from the harness. Refuses to overwrite existing
//     files unless --force. Replaces {{PROJECT_NAME}} in scaffold files only;
//     the name defaults to <dir>'s basename — pass --name only to differ.
//
//   update [--ref <ref>] [--force]
//     Pull harness changes into this project. Synced files are replaced with
//     the harness version; local `project:block` fences are extracted first
//     and re-inserted at their declared anchors. A drift guard refuses to
//     overwrite un-fenced local edits to synced files (run `diff` and
//     upstream them, wrap them in a project:block, or pass --force). Once an
//     edit has landed upstream, update recognizes the match and proceeds.
//     All or nothing: when any file is blocked, nothing is written and the
//     version pin in .harness.json stays. Without --ref it follows the ref the
//     project already uses: a branch moves, a tag stays until --ref names the
//     next one. Scaffold files are never touched by update, and files the
//     harness dropped are named, not deleted.
//
//   diff [--ref <ref>]
//     Compare local synced files (minus project blocks) against the harness
//     at the pinned ref (or --ref). Exit 1 on drift; the printed patch is
//     exactly what to apply in a harness-repo clone and PR upstream.
//
//   copy <file>
//     Fetch one harness file that does not exist locally yet — the way to
//     take a scaffold arrival that `update` reported but (by design) did not
//     write. Scaffold files get {{PROJECT_NAME}} replaced from .harness.json.
//
// Fence grammar (whole-line HTML comments, optionally behind a `#` comment
// prefix for shell/YAML files; no nesting):
//   <!-- harness:block:<slug> --> ... <!-- /harness:block -->
//     A named region of a synced file that a project block can anchor to.
//   <!-- project:block:<slug> anchor="<anchor>" --> ... <!-- /project:block -->
//     Project-local content preserved verbatim across harness updates.
//     anchor is one of:
//       - a harness block slug  -> re-insert immediately after that block's
//         close marker
//       - a literal heading line starting with '#' (e.g. "## Steps")
//         -> re-insert immediately after that heading line
//       - "end" -> re-insert at end of file
//     Include any desired blank separator lines INSIDE the fence; insertion
//     adds nothing outside the fenced lines.
//     In a shell or YAML file write the markers as `# <!-- project:block:... -->`
//     and `# <!-- /project:block -->`; a heading anchor there is any literal
//     line, e.g. a `# --- gates ---` comment the template carries.
//
// Harness content is fetched with plain git into a mirror clone under
// $HARNESS_CACHE_DIR (default ~/.cache/opsx-rails), so the tool has zero npm
// dependencies and reuses your existing git auth (private repos work).

import { execFileSync, spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { basename, dirname, join, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

export const DEFAULT_REPO = 'https://github.com/mzsbz/opsx-rails.git';
const MANIFEST_NAME = 'harness.manifest.json';
const CONFIG_NAME = '.harness.json';
const TEMPLATE_PREFIX = 'template/';
const TOKEN = '{{PROJECT_NAME}}';

// ---------------------------------------------------------------------------
// Fence parsing
// ---------------------------------------------------------------------------

// A fence line may carry a leading `#` comment prefix so shell and YAML files
// (the pre-push hook, the rails workflow) can hold fences the file's own
// syntax tolerates. The prefix is part of the marker line and rides with the
// block text verbatim. Only the prefixed form may be indented (a YAML `run:`
// block); a bare HTML-comment marker still has to start at column 0.
const OPEN_RE = {
  harness: /^(?:\s*#\s*)?<!--\s*harness:block:([A-Za-z0-9_-]+)\s*-->\s*$/,
  project: /^(?:\s*#\s*)?<!--\s*project:block:([A-Za-z0-9_-]+)\s+anchor="([^"]+)"\s*-->\s*$/,
};
const CLOSE_RE = {
  harness: /^(?:\s*#\s*)?<!--\s*\/harness:block\s*-->\s*$/,
  project: /^(?:\s*#\s*)?<!--\s*\/project:block\s*-->\s*$/,
};

/** Split into lines that keep their trailing newline, so join('') is lossless. */
function splitKeepEnds(content) {
  return content.length === 0 ? [] : content.split(/(?<=\n)/);
}

/**
 * Parse one fence family out of content.
 * Returns [{ slug, anchor|null, start, end }] with line indexes inclusive of
 * both markers. Throws on nesting, unterminated blocks, or a stray close.
 */
export function parseBlocks(content, family) {
  const lines = splitKeepEnds(content);
  const blocks = [];
  let open = null;
  for (let i = 0; i < lines.length; i++) {
    const bare = lines[i].replace(/\n$/, '');
    const openMatch = bare.match(OPEN_RE[family]);
    if (openMatch) {
      if (open) {
        throw new Error(
          `nested ${family}:block \`${openMatch[1]}\` inside \`${open.slug}\` at line ${i + 1}`,
        );
      }
      open = { slug: openMatch[1], anchor: openMatch[2] ?? null, start: i };
      continue;
    }
    if (CLOSE_RE[family].test(bare)) {
      if (!open) throw new Error(`stray ${family}:block close marker at line ${i + 1}`);
      blocks.push({ ...open, end: i });
      open = null;
    }
  }
  if (open) {
    throw new Error(`unterminated ${family}:block \`${open.slug}\` (opened at line ${open.start + 1})`);
  }
  return blocks;
}

/**
 * Remove all project blocks from content.
 * Returns { stripped, blocks: [{ slug, anchor, text }] } where text is the
 * exact byte run of the block, both markers included.
 */
export function stripProjectBlocks(content) {
  const lines = splitKeepEnds(content);
  const parsed = parseBlocks(content, 'project');
  const blocks = parsed.map((b) => ({
    slug: b.slug,
    anchor: b.anchor,
    text: lines.slice(b.start, b.end + 1).join(''),
  }));
  const drop = new Set();
  for (const b of parsed) for (let i = b.start; i <= b.end; i++) drop.add(i);
  const stripped = lines.filter((_, i) => !drop.has(i)).join('');
  return { stripped, blocks };
}

/**
 * Re-insert project blocks into (new) content at their anchors.
 * Returns { content, missing: [{ slug, anchor }] }. Blocks sharing an anchor
 * keep their relative order.
 *
 * Every anchor is resolved against the clean target before anything is
 * inserted, so an inserted block can neither shift another block's position
 * nor be mistaken for an anchor itself.
 */
export function insertProjectBlocks(content, blocks) {
  const lines = splitKeepEnds(content);
  const harness = parseBlocks(content, 'harness');
  const missing = [];
  const resolved = new Map(); // anchor -> index of the target line to insert before, or null
  const at = (anchor) => {
    if (resolved.has(anchor)) return resolved.get(anchor);
    let idx = null;
    if (anchor === 'end') {
      idx = lines.length;
    } else if (anchor.startsWith('#')) {
      const want = anchor.trim();
      const found = lines.findIndex((l) => l.replace(/\n$/, '').trim() === want);
      if (found !== -1) idx = found + 1;
    } else {
      const target = harness.find((h) => h.slug === anchor);
      if (target) idx = target.end + 1;
    }
    resolved.set(anchor, idx);
    return idx;
  };

  const inserts = new Map(); // target line index -> block texts, in block order
  for (const block of blocks) {
    const idx = at(block.anchor);
    if (idx === null) {
      missing.push({ slug: block.slug, anchor: block.anchor });
      continue;
    }
    if (!inserts.has(idx)) inserts.set(idx, []);
    inserts.get(idx).push(block.text);
  }

  // A piece that is followed by anything must end its last line, or the next
  // line is glued onto it (a block saved at end-of-file carries no newline).
  const out = [];
  const push = (text) => {
    if (text === '') return;
    if (out.length > 0 && !out[out.length - 1].endsWith('\n')) out[out.length - 1] += '\n';
    out.push(text);
  };
  for (let i = 0; i <= lines.length; i++) {
    for (const text of inserts.get(i) ?? []) push(text);
    if (i < lines.length) push(lines[i]);
  }
  const result = out.join('');
  parseBlocks(result, 'project'); // throws rather than hand back malformed fences
  return { content: result, missing };
}

// ---------------------------------------------------------------------------
// Git cache
// ---------------------------------------------------------------------------

function git(args, opts = {}) {
  return execFileSync('git', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, ...opts });
}

function cacheRoot() {
  return process.env.HARNESS_CACHE_DIR || join(homedir(), '.cache', 'opsx-rails');
}

/** Mirror-clone (or refresh) the harness repo; returns the mirror dir. */
export function ensureMirror(repoUrl) {
  const dir = join(cacheRoot(), repoUrl.replace(/[^A-Za-z0-9]+/g, '_'));
  if (!existsSync(dir)) {
    mkdirSync(cacheRoot(), { recursive: true });
    git(['clone', '--mirror', repoUrl, dir], { stdio: ['ignore', 'ignore', 'inherit'] });
  } else {
    git(['-C', dir, 'remote', 'update', '--prune'], { stdio: ['ignore', 'ignore', 'inherit'] });
  }
  return dir;
}

export function resolveRef(mirror, ref) {
  try {
    return git(['-C', mirror, 'rev-parse', '--verify', `${ref}^{commit}`], { stdio: ['ignore', 'pipe', 'ignore'] }).trim();
  } catch {
    throw new Error(`"${ref}" does not exist in the harness repository; pass --ref <tag or branch>`);
  }
}

/** File content at a ref, or null when the path does not exist there. */
export function showFile(mirror, sha, path) {
  try {
    return git(['-C', mirror, 'show', `${sha}:${path}`], { stdio: ['ignore', 'pipe', 'ignore'] });
  } catch {
    return null;
  }
}

/**
 * True when git records the path as an executable blob (mode 100755) at `sha`.
 * An absent path is simply not executable (ls-tree prints nothing, exit 0); a
 * git failure (bad mirror, bad sha) propagates — swallowing it would write an
 * executable script as 0644 and report success.
 */
export function isExecutableAt(mirror, sha, path) {
  const line = git(['-C', mirror, 'ls-tree', sha, '--', path], { stdio: ['ignore', 'pipe', 'pipe'] });
  return line.startsWith('100755 ');
}

/**
 * Write a harness file the way git would check it out: content plus the mode
 * the template blob carries, in both directions — a synced shell script that
 * lands 0644 fails at its first cron run with "permission denied", and a file
 * demoted upstream to a sourced library must not stay executable locally.
 */
function writeHarnessFile(localPath, content, executable) {
  mkdirSync(dirname(localPath), { recursive: true });
  writeFileSync(localPath, content);
  chmodSync(localPath, executable ? 0o755 : 0o644);
}

/** True when the local file's executable bit differs. Windows has no such bit. */
function modeDiffers(localPath, executable) {
  return process.platform !== 'win32' && ((statSync(localPath).mode & 0o111) !== 0) !== executable;
}

function loadManifestAt(mirror, sha) {
  const raw = showFile(mirror, sha, TEMPLATE_PREFIX + MANIFEST_NAME);
  if (raw === null) throw new Error(`no ${TEMPLATE_PREFIX}${MANIFEST_NAME} at ${sha}`);
  return JSON.parse(raw);
}

// ---------------------------------------------------------------------------
// Project root / config
// ---------------------------------------------------------------------------

export function findProjectRoot(startDir) {
  let dir = resolve(startDir);
  for (;;) {
    if (existsSync(join(dir, CONFIG_NAME))) return dir;
    const parent = dirname(dir);
    if (parent === dir) return null;
    dir = parent;
  }
}

function loadConfig(root) {
  return JSON.parse(readFileSync(join(root, CONFIG_NAME), 'utf8'));
}

function saveConfig(root, cfg) {
  writeFileSync(join(root, CONFIG_NAME), `${JSON.stringify(cfg, null, 2)}\n`);
}

// ---------------------------------------------------------------------------
// Verbs
// ---------------------------------------------------------------------------

export function init(dir, { name, repo = DEFAULT_REPO, ref = 'HEAD', force = false }) {
  const target = resolve(dir);
  name = name || basename(target);
  const mirror = ensureMirror(repo);
  const sha = resolveRef(mirror, ref);
  const manifest = loadManifestAt(mirror, sha);

  const files = Object.keys(manifest.files);
  const existing = files.filter((f) => existsSync(join(target, f)));
  if (existing.length > 0 && !force) {
    console.error('init: refusing to overwrite existing files (pass --force to override):');
    for (const f of existing) console.error(`  ${f}`);
    return 1;
  }

  for (const file of files) {
    const raw = showFile(mirror, sha, TEMPLATE_PREFIX + file);
    if (raw === null) throw new Error(`manifest lists ${file} but ${TEMPLATE_PREFIX}${file} is missing at ${sha}`);
    const content = manifest.files[file] === 'scaffold' ? raw.replaceAll(TOKEN, name) : raw;
    writeHarnessFile(join(target, file), content, isExecutableAt(mirror, sha, TEMPLATE_PREFIX + file));
  }
  saveConfig(target, { repo, ref: sha, refName: ref, project: name, projectBlocks: {} });

  console.log(`init: scaffolded ${files.length} files into ${target} (pinned ${sha.slice(0, 7)} = ${ref})`);
  console.log(`
Next steps:
  1. The machine needs git, node, gh, treehouse, openspec and claude, logged in
     to GitHub and Claude. SETUP.md in the harness repo says how.
  2. In the project, run \`claude "/opsx:setup"\`. It asks what the project is
     for, fills in its checks and CI, proves they work, and offers to create the
     GitHub repository. SETUP.md also lists the steps to do it by hand.`);
  return 0;
}

export function update({ ref = null, force = false, cwd = process.cwd() } = {}) {
  const root = findProjectRoot(cwd);
  if (!root) {
    console.error(`update: no ${CONFIG_NAME} found from ${cwd} upward — not a harness consumer`);
    return 1;
  }
  const cfg = loadConfig(root);
  const mirror = ensureMirror(cfg.repo);
  const refName = ref || cfg.refName || 'HEAD';
  const targetSha = resolveRef(mirror, refName);
  const pinnedSha = cfg.ref;
  const targetManifest = loadManifestAt(mirror, targetSha);
  let pinnedManifest = { files: {} };
  try {
    pinnedManifest = loadManifestAt(mirror, pinnedSha);
  } catch {
    // Without the old version, every upstream change looks like a local edit.
    const problem = `the pinned version ${pinnedSha.slice(0, 7)} cannot be read from ${cfg.repo}`;
    if (!force) {
      console.error(
        `update: ${problem}, so your edits cannot be told from harness changes. Nothing was written. ` +
          `Correct "ref" in ${CONFIG_NAME}, or commit your work, run again with --force and review the result with git diff.`,
      );
      return 1;
    }
    console.error(`update: ${problem}; continuing because of --force. Files the harness dropped since then are not listed.`);
  }

  const staged = [];
  const aborted = [];
  const conflicts = [];
  const notices = [];

  for (const [file, role] of Object.entries(targetManifest.files)) {
    if (role !== 'synced') continue;
    const targetContent = showFile(mirror, targetSha, TEMPLATE_PREFIX + file);
    if (targetContent === null) {
      conflicts.push({ file, reason: `listed in manifest but missing at ${targetSha.slice(0, 7)}` });
      continue;
    }
    const executable = isExecutableAt(mirror, targetSha, TEMPLATE_PREFIX + file);
    const localPath = join(root, file);
    if (!existsSync(localPath)) {
      staged.push({ file, content: targetContent, executable });
      notices.push(`new synced file: ${file}`);
      continue;
    }
    const local = readFileSync(localPath, 'utf8');
    let stripped;
    let blocks;
    try {
      ({ stripped, blocks } = stripProjectBlocks(local));
    } catch (err) {
      conflicts.push({ file, reason: `fence parse error: ${err.message}` });
      continue;
    }
    const pinnedContent =
      pinnedManifest.files[file] === 'synced' ? showFile(mirror, pinnedSha, TEMPLATE_PREFIX + file) : null;
    const baseline = pinnedContent ?? targetContent;
    // Drift that already matches the target is an upstreamed improvement
    // arriving back home — clean by definition, no --force needed (issue #2).
    if (stripped !== baseline && stripped !== targetContent && !force) {
      aborted.push({
        file,
        reason:
          'un-fenced local edits to a harness-owned file — run `diff` and upstream them, ' +
          'wrap them in a <!-- project:block:... --> fence, or pass --force to discard them',
      });
      continue;
    }
    const { content, missing } = insertProjectBlocks(targetContent, blocks);
    if (missing.length > 0) {
      conflicts.push({
        file,
        reason: `project block anchor(s) missing from new base: ${missing
          .map((m) => `\`${m.slug}\` -> anchor \`${m.anchor}\``)
          .join(', ')}`,
      });
      continue;
    }
    const newMode = modeDiffers(localPath, executable);
    if (newMode) notices.push(`${executable ? 'now' : 'no longer'} executable: ${file}`);
    if (content !== local || newMode) staged.push({ file, content, executable });
  }

  if (aborted.length > 0 || conflicts.length > 0) {
    for (const a of aborted) console.error(`update: ABORTED ${a.file}: ${a.reason}`);
    for (const c of conflicts) console.error(`update: CONFLICT ${c.file}: ${c.reason}`);
    console.error(`update: nothing was written; pin NOT advanced (still ${pinnedSha.slice(0, 7)})`);
    return 1;
  }

  for (const [file, role] of Object.entries(pinnedManifest.files)) {
    if (role !== 'synced' || targetManifest.files[file] === 'synced' || !existsSync(join(root, file))) continue;
    notices.push(
      targetManifest.files[file]
        ? `now owned by this project: ${file} — later updates leave it alone`
        : `no longer in the harness: ${file} — delete it unless this project still uses it`,
    );
  }

  for (const [file, role] of Object.entries(targetManifest.files)) {
    if (role === 'scaffold' && !existsSync(join(root, file))) {
      notices.push(
        `new scaffold file (init-only): ${file} — fetch it with \`node scripts/harness-sync.mjs copy ${file}\``,
      );
    }
  }

  for (const { file, content, executable } of staged) {
    writeHarnessFile(join(root, file), content, executable);
  }

  for (const n of notices) console.log(`update: ${n}`);
  console.log(`update: ${staged.length} file(s) written`);

  cfg.ref = targetSha;
  cfg.refName = refName;
  saveConfig(root, cfg);
  console.log(
    targetSha === pinnedSha
      ? `update: already at ${targetSha.slice(0, 7)} (${refName})`
      : `update: pin advanced to ${targetSha.slice(0, 7)} (${refName})`,
  );
  if (!ref && refName !== 'HEAD') {
    console.log(`update: this project follows ${refName}; pass --ref <tag> to move to another version`);
  }

  // The update itself succeeded, so an OpenSpec problem is reported loudly but
  // does not fail it; `change.mjs start` refuses until it is fixed.
  const openspecCheck = join(root, 'scripts', 'check-openspec.mjs');
  if (existsSync(openspecCheck)) {
    const res = spawnSync(process.execPath, [openspecCheck], { stdio: 'inherit' });
    if (res.status !== 0) {
      console.error('update: OpenSpec needs attention before the next change (see above).');
    }
  }
  return 0;
}

export function copy(file, { cwd = process.cwd() } = {}) {
  const root = findProjectRoot(cwd);
  if (!root) {
    console.error(`copy: no ${CONFIG_NAME} found from ${cwd} upward — not a harness consumer`);
    return 1;
  }
  const cfg = loadConfig(root);
  const mirror = ensureMirror(cfg.repo);
  const manifest = loadManifestAt(mirror, cfg.ref);
  const role = manifest.files[file];
  if (!role) {
    console.error(`copy: ${file} is not a harness file at the pinned ref (${cfg.ref.slice(0, 7)})`);
    return 1;
  }
  const localPath = join(root, file);
  if (existsSync(localPath)) {
    console.error(`copy: ${file} already exists locally — copy only fetches files you do not have (update owns synced files)`);
    return 1;
  }
  const raw = showFile(mirror, cfg.ref, TEMPLATE_PREFIX + file);
  if (raw === null) {
    console.error(`copy: ${TEMPLATE_PREFIX}${file} is missing at the pinned ref — manifest/tree mismatch upstream`);
    return 1;
  }
  const content = role === 'scaffold' ? raw.replaceAll(TOKEN, cfg.project) : raw;
  writeHarnessFile(localPath, content, isExecutableAt(mirror, cfg.ref, TEMPLATE_PREFIX + file));
  console.log(`copy: wrote ${file} (${role}) from ${cfg.ref.slice(0, 7)}`);
  return 0;
}

export function diff({ ref = null, cwd = process.cwd() } = {}) {
  const root = findProjectRoot(cwd);
  if (!root) {
    console.error(`diff: no ${CONFIG_NAME} found from ${cwd} upward — not a harness consumer`);
    return 1;
  }
  const cfg = loadConfig(root);
  const mirror = ensureMirror(cfg.repo);
  const sha = ref ? resolveRef(mirror, ref) : cfg.ref;
  const manifest = loadManifestAt(mirror, sha);

  let drift = false;
  const tmp = mkdtempSync(join(tmpdir(), 'harness-diff-'));
  try {
    for (const [file, role] of Object.entries(manifest.files)) {
      if (role !== 'synced') continue;
      const harnessContent = showFile(mirror, sha, TEMPLATE_PREFIX + file) ?? '';
      const localPath = join(root, file);
      if (!existsSync(localPath)) {
        console.log(`diff: ${file}: missing locally (synced file)`);
        drift = true;
        continue;
      }
      let stripped;
      try {
        ({ stripped } = stripProjectBlocks(readFileSync(localPath, 'utf8')));
      } catch (err) {
        console.error(`diff: ${file}: ${err.message}`);
        drift = true;
        continue;
      }
      if (stripped === harnessContent) continue;
      drift = true;
      const flat = file.replaceAll(sep, '__').replaceAll('/', '__');
      const a = join(tmp, `a__${flat}`);
      const b = join(tmp, `b__${flat}`);
      writeFileSync(a, harnessContent);
      writeFileSync(b, stripped);
      const res = spawnSync('git', ['diff', '--no-index', '--no-prefix', '--', a, b], {
        encoding: 'utf8',
      });
      // Rewrite the temp paths to meaningful display paths. git sometimes
      // strips a leading slash, so substitute both spellings.
      const src = `harness/${TEMPLATE_PREFIX}${file}`;
      const dst = `local/${file}`;
      const patch = (res.stdout || '')
        .replaceAll(a, src)
        .replaceAll(a.replace(/^\//, ''), src)
        .replaceAll(b, dst)
        .replaceAll(b.replace(/^\//, ''), dst);
      console.log(patch);
    }
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
  if (drift) {
    console.error(`diff: drift found vs ${sha.slice(0, 7)} — the patch above applies in a harness-repo clone (PR it upstream)`);
    return 1;
  }
  console.log(`diff: clean vs ${sha.slice(0, 7)}`);
  return 0;
}

// ---------------------------------------------------------------------------
// CLI
// ---------------------------------------------------------------------------

function parseArgs(argv) {
  const args = { _: [], force: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--force') args.force = true;
    else if (a === '--name') args.name = argv[++i];
    else if (a === '--ref') args.ref = argv[++i];
    else if (a === '--repo') args.repo = argv[++i];
    else if (a.startsWith('--')) throw new Error(`unknown flag ${a}`);
    else args._.push(a);
  }
  return args;
}

export function main(argv) {
  const args = parseArgs(argv);
  const verb = args._[0];
  try {
    if (verb === 'init') {
      if (!args._[1]) throw new Error('usage: init <dir> [--name <project>] [--repo <url>] [--ref <ref>] [--force]');
      return init(args._[1], args);
    }
    if (verb === 'update') return update(args);
    if (verb === 'diff') return diff(args);
    if (verb === 'copy') {
      if (!args._[1]) throw new Error('usage: copy <file>');
      return copy(args._[1], args);
    }
    console.error('usage: harness-sync <init|update|diff|copy> [options]');
    return 2;
  } catch (err) {
    console.error(`${verb ?? 'harness-sync'}: ${err.message}`);
    return 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = main(process.argv.slice(2));
}
