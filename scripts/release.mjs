#!/usr/bin/env node
// Release skeleton. The git-state gates below are the harness's contribution and
// are deliberately unbypassable: they run before anything is mutated, so a
// half-finished change loop can never ride out in a tag. Everything after the
// gates — version bumping, changelog generation, commit, tag — is
// project-specific and stubbed as TODOs.
//
// Usage: release.mjs [--bump=patch|minor|major] [--no-push] [--dry-run]
//                    [--summary=<text> | --summary-file=<path>]
//
// The `/release` command always passes --bump and --no-push so neither readline
// prompt fires; the prompts exist for a bare human invocation.

import { execSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import readline from 'node:readline/promises';
import { stdin as input, stdout as output } from 'node:process';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '..');

const BUMP_LEVELS = ['patch', 'minor', 'major'];
const USAGE =
  'Usage: release.mjs [--bump=patch|minor|major] [--no-push] [--dry-run] ' +
  '[--summary=<text> | --summary-file=<path>]';

export class ReleaseArgError extends Error {}

export function parseArgs(argv) {
  const result = { bump: null, noPush: false, dryRun: false, summary: null, summaryFile: null };
  for (const arg of argv) {
    if (arg === '--no-push') {
      result.noPush = true;
    } else if (arg === '--dry-run') {
      result.dryRun = true;
    } else if (arg.startsWith('--bump=')) {
      const value = arg.slice('--bump='.length);
      if (!BUMP_LEVELS.includes(value)) {
        throw new ReleaseArgError(
          `[release] Invalid --bump value "${value}". Accepted values: ${BUMP_LEVELS.join(', ')}.`,
        );
      }
      result.bump = value;
    } else if (arg.startsWith('--summary=')) {
      // Raw text; empty/whitespace is treated as "no body" at message-build time,
      // not an error. May contain spaces (the shell delivers it as one argv element).
      result.summary = arg.slice('--summary='.length);
    } else if (arg.startsWith('--summary-file=')) {
      const value = arg.slice('--summary-file='.length);
      if (!value) throw new ReleaseArgError(`[release] --summary-file requires a path. ${USAGE}`);
      result.summaryFile = value;
    } else {
      throw new ReleaseArgError(`[release] Unknown flag "${arg}". ${USAGE}`);
    }
  }
  if (result.summary !== null && result.summaryFile !== null) {
    throw new ReleaseArgError(
      `[release] --summary and --summary-file are mutually exclusive. ${USAGE}`,
    );
  }
  return result;
}

export function readSummaryFile(filePath) {
  try {
    return readFileSync(filePath, 'utf8');
  } catch (err) {
    throw new ReleaseArgError(
      `[release] Could not read --summary-file path "${filePath}": ${err.message}`,
    );
  }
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
// Project-specific steps — TODO
// --------------------------------------------------------------------------

// TODO: report what the release would contain and recommend a bump level.
// A reference implementation reads the previous `v*` tag, lists the change
// directories archived since it, and derives a PATCH/MINOR recommendation from
// each archived proposal's New/Modified Capabilities sections.
function reportAndRecommend() {
  throw new Error('TODO: implement project release steps (recommendation analysis)');
}

// TODO: bump the version. A reference implementation reads the root
// package.json version, applies the semver bump, and writes it back to the root
// plus every workspace package.json discovered from the `workspaces` globs.
function bumpVersion(_level) {
  throw new Error('TODO: implement project release steps (version bump)');
}

// TODO: generate the changelog section. A reference implementation builds one
// bullet per archived change (slug, archive-dir link, the proposal's first
// `## Why` paragraph) and prepends it under CHANGELOG.md's `# Changelog` title.
function writeChangelog(_newVersion) {
  throw new Error('TODO: implement project release steps (changelog)');
}

// TODO: stage the mutated files, commit `chore(release): v<new>` with the
// summary as the body (feed it on stdin via `git commit -F -` so em-dashes and
// quotes survive; never `--no-verify`), then create the annotated tag `v<new>`.
// On commit failure, print the exact `git add / git commit / git tag` recovery
// sequence rather than retrying.
function commitAndTag(_newVersion, _summary) {
  throw new Error('TODO: implement project release steps (commit + tag)');
}

// --------------------------------------------------------------------------

export async function main(argv = process.argv.slice(2)) {
  let args;
  try {
    args = parseArgs(argv);
    if (args.summaryFile) args.summary = readSummaryFile(args.summaryFile);
  } catch (err) {
    if (err instanceof ReleaseArgError) {
      console.error(err.message);
      process.exit(2);
    }
    throw err;
  }

  // Gates first. Nothing below runs until every one of these passes.
  checkInFlightChanges();
  checkNoChangeBranches();
  checkCleanWorkingTree();
  checkOnMain();
  checkSyncWithOriginMain();
  console.log('[release] Git-state gates passed.');

  let bumpLevel = args.bump;
  let rl = null;
  try {
    reportAndRecommend();

    if (!bumpLevel && !args.dryRun) {
      rl = readline.createInterface({ input, output });
      const answer = (await rl.question(`Bump level (patch/minor/major)? `)).trim().toLowerCase();
      if (!BUMP_LEVELS.includes(answer)) {
        die(`[release] Bump level must be one of: patch, minor, major. Got "${answer}".`);
      }
      bumpLevel = answer;
    }

    const newVersion = bumpVersion(bumpLevel);
    writeChangelog(newVersion);

    if (args.dryRun) {
      console.log('--- Dry run: nothing mutated ---');
      return;
    }

    commitAndTag(newVersion, args.summary);

    if (args.noPush) {
      console.log(
        `Skipped push. Tag v${newVersion} exists locally. Run later: git push origin HEAD v${newVersion}`,
      );
      return;
    }

    if (!rl) rl = readline.createInterface({ input, output });
    const push = (await rl.question(`Push commit and tag to origin? (y/N) `)).trim().toLowerCase();
    if (push === 'y' || push === 'yes') {
      try {
        execSync(`git push origin HEAD v${newVersion}`, { cwd: repoRoot, stdio: 'inherit' });
      } catch (err) {
        die(`[release] git push failed: ${err.message}`);
      }
      console.log(`Pushed v${newVersion}.`);
    } else {
      console.log(
        `Skipped push. Tag v${newVersion} exists locally. Run later: git push origin HEAD v${newVersion}`,
      );
    }
  } catch (err) {
    die(`[release] ${err.message}`);
  } finally {
    if (rl) rl.close();
  }
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}
