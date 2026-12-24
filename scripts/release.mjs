#!/usr/bin/env node
// Prepares a release: checks the git state, then sets the version, puts the
// notes into CHANGELOG.md, commits and tags. The git-state gates cannot be
// bypassed and run before anything is changed, so a half-finished change can
// never ride out in a tag.
//
// It asks nothing and never pushes. It prints the command that does.
//
// Usage: release.mjs --dry-run
//        release.mjs --notes-file=<path> [--bump=patch|minor|major] [--dry-run]
//
// The first form reports what a release would hold. The first release takes the
// version in pyproject.toml as it is; every later one needs --bump. uv is in
// the dev shell only, so run this through `nix develop --command`. The
// `/release` command does so.

import { execSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '..');

const BUMP_LEVELS = ['patch', 'minor', 'major'];
const USAGE =
  'Usage: release.mjs --dry-run | ' +
  'release.mjs --notes-file=<path> [--bump=patch|minor|major] [--dry-run]';

export class ReleaseArgError extends Error {}

export function parseArgs(argv) {
  const result = { bump: null, dryRun: false, notesFile: null };
  for (const arg of argv) {
    if (arg === '--dry-run') {
      result.dryRun = true;
    } else if (arg.startsWith('--bump=')) {
      const value = arg.slice('--bump='.length);
      if (!BUMP_LEVELS.includes(value)) {
        throw new ReleaseArgError(
          `[release] Invalid --bump value "${value}". Accepted values: ${BUMP_LEVELS.join(', ')}.`,
        );
      }
      result.bump = value;
    } else if (arg.startsWith('--notes-file=')) {
      result.notesFile = arg.slice('--notes-file='.length);
    } else {
      throw new ReleaseArgError(`[release] Unknown flag "${arg}". ${USAGE}`);
    }
  }
  const reportOnly = result.dryRun && !result.bump && result.notesFile === null;
  if (!reportOnly && !result.notesFile) {
    throw new ReleaseArgError(`[release] A release needs --notes-file=<path>. ${USAGE}`);
  }
  return result;
}

export function readNotes(filePath) {
  let notes;
  try {
    notes = readFileSync(filePath, 'utf8').trim();
  } catch (err) {
    throw new ReleaseArgError(`[release] Could not read the notes: ${err.message}`);
  }
  if (!notes) throw new ReleaseArgError(`[release] The notes are empty: ${filePath}`);
  return notes;
}

function die(msg, code = 1) {
  console.error(msg);
  process.exit(code);
}

function sh(cmd) {
  return execSync(cmd, { cwd: repoRoot, stdio: ['ignore', 'pipe', 'pipe'] }).toString();
}

function shTry(cmd) {
  try {
    return { ok: true, out: sh(cmd) };
  } catch (err) {
    return { ok: false, err };
  }
}

// --------------------------------------------------------------------------
// Gates — unbypassable, run before any mutation
// --------------------------------------------------------------------------

/** Change branches in `git branch --list 'change/*'` output. Every change
 *  worktree holds one, so this covers worktrees too. */
export function changeBranches(branchListOutput) {
  // The current branch is prefixed `* `, one checked out in a worktree `+ `.
  return branchListOutput.split('\n').map((l) => l.replace(/^[*+]?\s*/, '').trim()).filter((b) => b.startsWith('change/'));
}

function checkInFlightChanges() {
  const changesDir = path.join(repoRoot, 'openspec', 'changes');
  if (!existsSync(changesDir)) return; // no change loop in this repo yet
  const offenders = [];
  for (const entry of readdirSync(changesDir, { withFileTypes: true })) {
    if (!entry.isDirectory() || entry.name === 'archive') continue;
    offenders.push(entry.name);
  }
  if (offenders.length > 0) {
    die(
      `[release] In-flight OpenSpec changes detected under openspec/changes/: ` +
        offenders.join(', ') +
        `\nArchive or remove these directories before cutting a release.`,
    );
  }
}

function checkNoChangeBranches() {
  const branches = changeBranches(sh(`git branch --list 'change/*'`));
  if (branches.length === 0) return;
  die(
    `[release] In-flight OpenSpec change branches detected:\n` +
      branches.map((b) => `  - ${b}`).join('\n') +
      `\nMerge each one and close it out with \`/opsx:archive <slug>\` before cutting a release.`,
  );
}

function checkCleanWorkingTree() {
  const porcelain = sh('git status --porcelain');
  if (porcelain.trim().length > 0) {
    die(
      `[release] Working tree is not clean. \`git status --porcelain\` output:\n` +
        porcelain +
        `\nCommit or stash your changes before cutting a release.`,
    );
  }
}

function checkOnMain() {
  const currentBranch = sh('git rev-parse --abbrev-ref HEAD').trim();
  if (currentBranch !== 'main') {
    die(`[release] Current branch is \`${currentBranch}\`, not \`main\`. Releases are cut from \`main\`.`);
  }
}

function checkSyncWithOriginMain() {
  // Fetch-free by design: this compares against the remote-tracking ref as of
  // the last fetch. The `/release` command fetches first.
  const resolved = shTry('git rev-parse --verify --quiet refs/remotes/origin/main');
  if (!resolved.ok || !resolved.out.trim()) {
    console.log(
      `[release] Skipping origin/main sync check: refs/remotes/origin/main not found ` +
        `(no remote configured, or never fetched).`,
    );
    return;
  }
  const [behindStr, aheadStr] = sh('git rev-list --left-right --count origin/main...HEAD')
    .trim()
    .split(/\s+/);
  const behind = Number(behindStr);
  if (behind > 0) {
    die(
      `[release] Local \`main\` is behind \`origin/main\` by ${behind} commit(s) ` +
        `(ahead by ${Number(aheadStr)}). This compares against the last fetch. Run ` +
        `\`git pull --ff-only origin main\` before releasing.`,
    );
  }
  if (Number(aheadStr) > 0) {
    console.log(
      `[release] ${aheadStr} commit(s) not on \`origin/main\`; pushing the release pushes them too:\n` +
        sh('git log --oneline origin/main..HEAD').trimEnd(),
    );
  }
}

// --------------------------------------------------------------------------
// What has to fit together, also checked before any change
// --------------------------------------------------------------------------

const VERSION = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const CHANGELOG = path.join(repoRoot, 'CHANGELOG.md');
const CHANGELOG_TITLE = '# Changelog';

function uv(args) {
  const done = shTry(`uv ${args}`);
  // The shell's exit code for a command it cannot find.
  if (!done.ok && done.err.status === 127) {
    die(
      '[release] uv was not found. Run this in the dev shell: ' +
        'nix develop --command node scripts/release.mjs',
    );
  }
  return done;
}

/** What `uv version` answers, which has to be three numbers. */
function versionFromUv(args) {
  const asked = uv(`version ${args}`);
  if (!asked.ok) die(`[release] Could not read the version. ${asked.err.message}`);
  const version = asked.out.trim();
  if (!VERSION.test(version)) {
    die(`[release] The version "${version}" is not three numbers, such as 0.1.0.`);
  }
  return version;
}

/** The `v*` tags and their hashes, from lines of a hash and a ref. */
function versionTags(refs) {
  const prefix = 'refs/tags/';
  return new Map(
    refs
      .split('\n')
      .map((line) => line.split('\t'))
      .filter(([, ref]) => ref?.startsWith(`${prefix}v`))
      .map(([hash, ref]) => [ref.slice(prefix.length), hash]),
  );
}

/** The `v*` tags, which have to be the same here and on origin. This also finds
 *  a release that was prepared and never pushed. */
function checkedTags() {
  const asked = shTry('git ls-remote --refs --tags origin');
  if (!asked.ok) die(`[release] Could not read the tags on origin. ${asked.err.message}`);
  const there = versionTags(asked.out);
  const local = versionTags(sh("git for-each-ref --format='%(objectname)%09%(refname)' refs/tags"));
  const problems = [];
  for (const tag of new Set([...local.keys(), ...there.keys()])) {
    if (!there.has(tag)) {
      problems.push(`${tag} is missing on origin. Publish that release, or undo it.`);
    } else if (!local.has(tag)) {
      problems.push(`${tag} is missing here. Run \`git fetch --tags origin main\`.`);
    } else if (local.get(tag) !== there.get(tag)) {
      problems.push(`${tag} is not the same here and on origin.`);
    }
  }
  if (problems.length > 0) {
    die(`[release] The version tags differ:\n` + problems.map((p) => `  - ${p}`).join('\n'));
  }
  return [...local.keys()];
}

/** The tag with the highest version, or null. */
function newestTag(tags) {
  const numbers = (tag) => tag.slice(1).split('.').map(Number);
  const released = tags.filter((tag) => VERSION.test(tag.slice(1)));
  released.sort((a, b) => {
    const [x, y] = [numbers(a), numbers(b)];
    return x[0] - y[0] || x[1] - y[1] || x[2] - y[2];
  });
  return released.at(-1) ?? null;
}

function checkVersionFits(version, tag) {
  if (tag && tag !== `v${version}`) {
    die(
      `[release] pyproject.toml says ${version}, but the newest tag is ${tag}. ` +
        `Set it back to ${tag.slice(1)}; the release raises it.`,
    );
  }
  const locked = uv('lock --check');
  if (!locked.ok) die(`[release] uv.lock is not up to date. ${locked.err.message}`);
}

/** The text of CHANGELOG.md, or only its title when there is none yet. */
function checkedChangelog() {
  if (!existsSync(CHANGELOG)) return `${CHANGELOG_TITLE}\n`;
  const text = readFileSync(CHANGELOG, 'utf8');
  if (!text.startsWith(`${CHANGELOG_TITLE}\n`)) {
    die(`[release] CHANGELOG.md does not begin with "${CHANGELOG_TITLE}".`);
  }
  return text;
}

function checkBump(bump, version, tag) {
  if (!tag && bump) {
    die(
      `[release] The first release is the version already there, ${version}. ` +
        `Leave out --bump.`,
    );
  }
  if (tag && !bump) {
    die(`[release] A release after ${tag} needs --bump=${BUMP_LEVELS.join('|')}.`);
  }
}

// --------------------------------------------------------------------------
// The release
// --------------------------------------------------------------------------

/** Material for whoever writes the notes. It gets into no file. */
function report(version, tag) {
  const archived = (commit) =>
    sh(`git ls-tree -d --name-only ${commit} openspec/changes/archive/`)
      .split('\n')
      .filter(Boolean)
      .map((folder) => path.basename(folder));
  const before = new Set(tag ? archived(tag) : []);
  const changes = archived('HEAD').filter((change) => !before.has(change));
  console.log(
    `\nVersion: ${version}\nNewest tag: ${tag ?? 'none'}\n` +
      `Archived ${tag ? 'since then' : 'so far'}:\n` +
      (changes.map((change) => `  ${change}`).join('\n') || '  nothing'),
  );
}

function today() {
  const now = new Date();
  const two = (number) => String(number).padStart(2, '0');
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

/** The commands of a release, after CHANGELOG.md is written. They are shown, run
 *  and, after a failure, printed again from this one list. */
function releaseCommands(version, isFirst) {
  return [
    ...(isFirst ? [] : [`uv version ${version} --no-sync`]),
    'git add CHANGELOG.md pyproject.toml uv.lock',
    `git commit -m "chore(release): v${version}" -m "The notes are in CHANGELOG.md."`,
    `git tag -a v${version} -m "lidar-to-3d ${version}"`,
  ];
}

const indented = (commands) => commands.map((command) => `  ${command}`).join('\n');

function carryOut(changelog, commands) {
  const undo = `git reset --hard ${sh('git rev-parse HEAD').trim()}`;
  const howToUndo =
    `To undo the release instead:\n` + indented([undo, 'git clean -f CHANGELOG.md']);
  try {
    writeFileSync(CHANGELOG, changelog);
  } catch (err) {
    die(
      `[release] Could not write CHANGELOG.md: ${err.message}\n\n${howToUndo}\n` +
        `To finish it, undo it first, then run the script again.`,
    );
  }
  for (const [done, command] of commands.entries()) {
    try {
      execSync(command, { cwd: repoRoot, stdio: ['ignore', 'inherit', 'inherit'] });
    } catch {
      die(
        `\n[release] This command failed; what it printed is above:\n${indented([command])}\n\n` +
          `Run the commands below in ${repoRoot}, in the dev shell.\n\n` +
          `To finish the release, once the cause is fixed:\n` +
          `${indented(commands.slice(done))}\n\n${howToUndo}`,
      );
    }
  }
}

// --------------------------------------------------------------------------

export function main(argv = process.argv.slice(2)) {
  let args;
  let notes = null;
  try {
    args = parseArgs(argv);
    if (args.notesFile) notes = readNotes(args.notesFile);
  } catch (err) {
    if (err instanceof ReleaseArgError) die(err.message, 2);
    throw err;
  }

  // Gates first. Nothing below runs until every one of these passes.
  checkInFlightChanges();
  checkNoChangeBranches();
  checkCleanWorkingTree();
  checkOnMain();
  checkSyncWithOriginMain();
  console.log('[release] Git-state gates passed.');

  const tag = newestTag(checkedTags());
  const version = versionFromUv('--short');
  checkVersionFits(version, tag);
  const changelog = checkedChangelog();
  if (notes) checkBump(args.bump, version, tag);

  report(version, tag);
  if (!notes) return;

  const next = tag ? versionFromUv(`--bump ${args.bump} --dry-run --short`) : version;
  const section = `## ${next} (${today()})\n\n${notes}\n`;
  const older = changelog.slice(CHANGELOG_TITLE.length).trimStart();
  const commands = releaseCommands(next, !tag);

  if (args.dryRun) {
    console.log(
      `\nNew in CHANGELOG.md:\n\n${section}\nCommands that follow:\n${indented(commands)}\n\n` +
        `[release] Dry run: nothing was changed.`,
    );
    return;
  }

  carryOut(`${CHANGELOG_TITLE}\n\n${section}${older && `\n${older}`}`, commands);
  console.log(
    `\n[release] v${next} is ready, and only here.\n\nTo publish it:\n` +
      indented([`git push --atomic origin HEAD v${next}`]),
  );
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  main();
}
