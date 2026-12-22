#!/usr/bin/env node
// The git, treehouse and GitHub side of one OpenSpec change. OpenSpec's own
// skills write the plan, the code and the archive; this script owns the steps
// around them, and refuses to open a pull request for unfinished work.
//
//   start <name>    Lease a treehouse worktree on change/<name>, up to date with
//                   origin/main, and install the project's dependencies. Prints
//                   the worktree path as its last line. Safe to repeat.
//   list            Print every open change: name, worktree path.
//   pr <name> --title <t> --body-file <f>
//                   Check the change is complete, merge the latest main, push
//                   once, and open the pull request. Run it again after a fix to
//                   push and refresh the body.
//   finish <name>   After the merge: post the closing report, close the tracking
//                   issue, return the worktree, delete the branch.
//
// Exit 0 = done, 1 = refused or failed (the reason is printed), 2 = usage.
// Node built-ins only; needs git, gh, treehouse and openspec on PATH.

import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

class Refusal extends Error {}
const refuse = (msg) => { throw new Refusal(msg); };

/** Run a command and return its stdout; its stderr reaches the user. */
function out(cmd, args, cwd) {
  return execFileSync(cmd, args, { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'] }).trim();
}

/** Run a command for its effect. Its output goes to stderr: stdout is ours. */
function run(cmd, args, cwd) {
  const res = spawnSync(cmd, args, { cwd, stdio: ['ignore', 2, 2] });
  if (res.error) refuse(`could not run ${cmd}: ${res.error.message}`);
  return res.status === 0;
}

const ok = (cmd, args, cwd) => spawnSync(cmd, args, { cwd, stdio: 'ignore' }).status === 0;
const branchOf = (name) => `change/${name}`;

/** The main checkout, from anywhere inside it or one of its worktrees. */
function mainCheckout() {
  return dirname(out('git', ['rev-parse', '--path-format=absolute', '--git-common-dir']));
}

/** Leased change worktrees, from treehouse: [{ name, path }]. */
function changeWorktrees(root) {
  return JSON.parse(out('treehouse', ['status', '--json'], root) || '[]')
    .filter((w) => w.branch?.startsWith('change/'))
    .map((w) => ({ name: w.branch.slice('change/'.length), path: w.path }));
}

const worktreeOf = (root, name) => changeWorktrees(root).find((w) => w.name === name)?.path ?? null;

function stagedFindings(worktree) {
  const dir = join(worktree, '.raise');
  return existsSync(dir) ? readdirSync(dir).filter((f) => f.endsWith('-verdict.json')) : [];
}

function requireSettled(worktree) {
  const dirty = out('git', ['status', '--porcelain'], worktree);
  if (dirty) refuse(`uncommitted work in ${worktree}:\n${dirty}`);
  const findings = stagedFindings(worktree);
  if (findings.length) {
    refuse(`findings not filed yet in ${join(worktree, '.raise')}: ${findings.join(', ')}. The parent session files each one, then deletes the pair.`);
  }
}

// ---------------------------------------------------------------------------
// Completeness checks (pure, tested directly)
// ---------------------------------------------------------------------------

/** Task lines whose box is not ticked. */
export function openTasks(tasksMd) {
  return tasksMd.split('\n').filter((l) => /^\s*[-*]\s+\[[^\]]?\]/.test(l) && !/^\s*[-*]\s+\[[xX]\]/.test(l)).map((l) => l.trim());
}

/** Requirement name -> scenario titles, for the lines of one spec or section. */
function requirements(lines) {
  const found = new Map();
  let current = null;
  for (const line of lines) {
    const req = line.match(/^### Requirement:\s*(.+?)\s*$/);
    const scenario = line.match(/^#### Scenario:\s*(.+?)\s*$/);
    if (req) found.set(req[1], (current = []));
    else if (scenario && current) current.push(scenario[1]);
  }
  return found;
}

/** What a delta spec says that the live spec does not show yet. */
export function unsynced(delta, live) {
  const sections = {};
  let section = null;
  for (const line of delta.split(/\r?\n/)) {
    const m = line.match(/^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements/);
    if (m) section = sections[m[1]] ??= [];
    else if (/^## /.test(line)) section = null;
    else section?.push(line);
  }
  const have = requirements((live ?? '').split(/\r?\n/));
  const problems = [];
  for (const [name, scenarios] of requirements([...(sections.ADDED ?? []), ...(sections.MODIFIED ?? [])])) {
    if (!have.has(name)) problems.push(`missing requirement "${name}"`);
    else for (const s of scenarios) if (!have.get(name).includes(s)) problems.push(`"${name}" is missing scenario "${s}"`);
  }
  for (const name of requirements(sections.REMOVED ?? []).keys()) {
    if (have.has(name)) problems.push(`"${name}" should be gone`);
  }
  for (const line of sections.RENAMED ?? []) {
    const m = line.match(/^\s*[-*]?\s*(FROM|TO):\s*`?(?:### Requirement:\s*)?(.+?)`?\s*$/);
    if (m?.[1] === 'FROM' && have.has(m[2])) problems.push(`"${m[2]}" should be renamed`);
    if (m?.[1] === 'TO' && !have.has(m[2])) problems.push(`missing renamed requirement "${m[2]}"`);
  }
  return problems;
}

/** What is wrong with a pull request title and body, given the tracking issue. */
export function prTextProblems(name, title, body, issue) {
  const problems = [];
  if (!new RegExp(`^[a-z]+(\\([^)]+\\))?!?: land ${name}$`).test(title)) {
    problems.push(`title must read "<type>(<scope>): land ${name}"`);
  }
  if (/^(#|Tracking issue:|\s*$)/.test(body.split('\n')[0])) problems.push('body must open with one sentence saying what shipped');
  if (!new RegExp(`^Tracking issue: #${issue}\\b`, 'm').test(body)) problems.push(`body must carry "Tracking issue: #${issue}"`);
  for (const h of ['## What', '## Verification', '## Remaining threads']) {
    if (!body.split('\n').some((l) => l.trim() === h)) problems.push(`body has no "${h}" section`);
  }
  if (/\b(close[sd]?|fix(e[sd])?|resolve[sd]?):?\s+#\d+/i.test(body)) {
    problems.push('body uses a GitHub closing keyword; `finish` closes the issue');
  }
  return problems;
}

/** Archive directories holding this change: "<date>-<name>", or the bare name. */
const archivesOf = (dirs, name) => dirs.filter((d) => d === name || d.replace(/^\d{4}-\d{2}-\d{2}-/, '') === name);

function specFiles(dir, rel = '') {
  if (!existsSync(join(dir, rel))) return [];
  return readdirSync(join(dir, rel), { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? specFiles(dir, join(rel, e.name)) : e.name === 'spec.md' ? [join(rel, e.name)] : []);
}

/** Every reason this change is not finished, plus its tracking issue number. */
export function changeProblems(worktree, name) {
  const changes = join(worktree, 'openspec', 'changes');
  if (existsSync(join(changes, name))) return { problems: [`openspec/changes/${name} is not archived yet`] };
  const archive = join(changes, 'archive');
  const dirs = existsSync(archive) ? archivesOf(readdirSync(archive), name) : [];
  if (dirs.length !== 1) return { problems: [`expected one archive entry for ${name}, found ${dirs.length}`] };

  const problems = [];
  const dir = join(archive, dirs[0]);
  const read = (f) => (existsSync(join(dir, f)) ? readFileSync(join(dir, f), 'utf8') : null);
  const tasks = read('tasks.md');
  if (tasks === null) problems.push('the archived change has no tasks.md');
  else for (const t of openTasks(tasks)) problems.push(`unfinished task: ${t}`);
  const issue = read('proposal.md')?.match(/Tracking issue:\s*#(\d+)/)?.[1];
  if (!issue) problems.push('proposal.md has no "Tracking issue: #<number>" line');
  for (const rel of specFiles(join(dir, 'specs'))) {
    const live = join(worktree, 'openspec', 'specs', rel);
    const found = unsynced(readFileSync(join(dir, 'specs', rel), 'utf8'), existsSync(live) ? readFileSync(live, 'utf8') : null);
    for (const p of found) problems.push(`openspec/specs/${rel}: ${p}`);
  }
  return { problems, issue };
}

// ---------------------------------------------------------------------------
// Verbs
// ---------------------------------------------------------------------------

function start(name) {
  const root = mainCheckout();
  if (!run(process.execPath, [join(root, 'scripts', 'check-openspec.mjs')], root)) refuse('fix the OpenSpec setup above first');
  let path = worktreeOf(root, name);
  if (!path) {
    if (!run('git', ['fetch', '--quiet', 'origin', 'main'], root)) refuse('could not fetch origin/main');
    const exists = ok('git', ['rev-parse', '--verify', '--quiet', `refs/heads/${branchOf(name)}`], root);
    const lease = ['get', '--lease', '--lease-holder', branchOf(name)];
    path = out('treehouse', exists ? lease : [...lease, '-b', branchOf(name)], root).split('\n').pop();
    if (exists && !run('git', ['switch', '--quiet', branchOf(name)], path)) refuse(`could not switch ${path} to ${branchOf(name)}`);
    if (!exists && !run('git', ['merge', '--quiet', '--ff-only', 'origin/main'], path)) {
      refuse(`${path} was cut from a main with unpushed commits; push or drop them, then \`treehouse return\` it`);
    }
  }
  // `pr` relies on the pre-push gate; arm it unless the project has its own hooks.
  if (!ok('git', ['config', 'core.hooksPath'], root)) run('git', ['config', 'core.hooksPath', '.githooks'], root);
  if (!run('sh', ['scripts/project.sh', 'setup'], path)) refuse(`dependency setup failed in ${path}`);
  console.log(path);
}

function list() {
  for (const w of changeWorktrees(mainCheckout())) console.log(`${w.name}\t${w.path}`);
}

function pr(name, { title, bodyFile }) {
  if (!title || !bodyFile) refuse('pr needs --title and --body-file');
  const body = readFileSync(resolve(bodyFile), 'utf8');
  const branch = branchOf(name);
  const path = worktreeOf(mainCheckout(), name) ?? refuse(`no treehouse worktree is on ${branch}`);
  requireSettled(path);

  if (!run('git', ['fetch', '--quiet', 'origin', 'main'], path)) refuse('could not fetch origin/main');
  if (!run('git', ['merge', '--no-edit', 'origin/main'], path)) {
    const files = out('git', ['diff', '--name-only', '--diff-filter=U'], path);
    run('git', ['merge', '--abort'], path);
    refuse(`merging origin/main conflicts in:\n${files}\nMerge it by hand in ${path}, then run this again.`);
  }

  const { problems, issue } = changeProblems(path, name);
  if (issue) problems.push(...prTextProblems(name, title, body, issue));
  if (problems.length) refuse(`${name} is not ready for a pull request:\n  - ${problems.join('\n  - ')}`);
  if (!run('openspec', ['validate', '--specs'], path)) refuse('the live specs do not validate');

  // The hook runs the repo checks and the project's gates on push. Without it,
  // run the same script here.
  const hooks = spawnSync('git', ['config', 'core.hooksPath'], { cwd: path, encoding: 'utf8' }).stdout.trim();
  if (hooks !== '.githooks' && !run('sh', ['.githooks/pre-push'], path)) refuse('the project checks failed');
  if (!run('git', ['push', '-u', 'origin', branch], path)) refuse('the push failed; the reason is above');

  const [open] = JSON.parse(out('gh', ['pr', 'list', '--head', branch, '--state', 'open', '--json', 'number,url'], path));
  if (open) {
    out('gh', ['pr', 'edit', String(open.number), '--title', title, '--body-file', resolve(bodyFile)], path);
    console.log(`updated ${open.url}`);
  } else {
    console.log(out('gh', ['pr', 'create', '--base', 'main', '--head', branch, '--title', title, '--body-file', resolve(bodyFile)], path));
  }
}

function finish(name) {
  const root = mainCheckout();
  const branch = branchOf(name);
  const [merged] = JSON.parse(out('gh', ['pr', 'list', '--head', branch, '--state', 'merged', '--json', 'number,body,headRefOid'], root));
  if (!merged) refuse(`no merged pull request for ${branch}`);

  // Nothing is removed until everything on the branch is known to be merged.
  const path = worktreeOf(root, name);
  if (path) {
    if ((realpathSync(process.cwd()) + sep).startsWith(realpathSync(path) + sep)) refuse(`run finish from ${root}, not from the worktree it returns`);
    requireSettled(path);
  }
  const hasBranch = ok('git', ['rev-parse', '--verify', '--quiet', `refs/heads/${branch}`], root);
  if (hasBranch && out('git', ['rev-parse', branch], root) !== merged.headRefOid) {
    refuse(`${branch} has commits that are not in the merged pull request #${merged.number}`);
  }

  if (!run('git', ['fetch', '--quiet', 'origin', 'main'], root)) refuse('could not fetch origin/main');
  const landed = out('git', ['ls-tree', '--name-only', 'origin/main:openspec/changes/archive'], root).split('\n');
  const [archived] = archivesOf(landed, name);
  if (!archived) refuse(`#${merged.number} is merged but origin/main has no archive entry for ${name}`);

  const issue = merged.body.match(/Tracking issue:\s*#(\d+)/)?.[1];
  if (!issue) refuse(`#${merged.number} names no tracking issue`);
  const landedIn = `Landed in #${merged.number}.`;
  const { state, comments } = JSON.parse(out('gh', ['issue', 'view', issue, '--json', 'state,comments'], root));
  if (!comments.some((c) => c.body.startsWith(landedIn))) {
    const dir = mkdtempSync(join(tmpdir(), 'change-finish-'));
    const file = join(dir, 'report.md');
    writeFileSync(file, `${landedIn} Archived: \`openspec/changes/archive/${archived}\`.\n\n${merged.body}\n`);
    out('gh', ['issue', 'comment', issue, '--body-file', file], root);
    rmSync(dir, { recursive: true });
  }
  if (state === 'OPEN') out('gh', ['issue', 'close', issue, '--reason', 'completed'], root);

  // Checked clean above, so --force only skips the prompt.
  if (path && !run('treehouse', ['return', path, '--force'], root)) refuse(`could not return ${path}`);
  if (hasBranch) out('git', ['branch', '-D', branch], root);
  const onMain = out('git', ['rev-parse', '--abbrev-ref', 'HEAD'], root) === 'main';
  if (!onMain || !run('git', ['merge', '--quiet', '--ff-only', 'origin/main'], root)) {
    console.error(`change: ${root} was not updated; run \`git pull\` on main there`);
  }
  console.log(`finished ${name}: pull request #${merged.number}, issue #${issue} closed`);
}

const USAGE = 'usage: change.mjs start <name> | list | pr <name> --title <t> --body-file <f> | finish <name>';

export function main(argv) {
  const [verb, ...rest] = argv;
  const opts = {};
  const names = [];
  for (let i = 0; i < rest.length; i++) {
    if (rest[i] === '--title') opts.title = rest[++i];
    else if (rest[i] === '--body-file') opts.bodyFile = rest[++i];
    else names.push(rest[i]);
  }
  const verbs = { start, pr, finish };
  const valid = verb === 'list' ? names.length === 0 : verbs[verb] && names.length === 1 && /^[a-z0-9]+(-[a-z0-9]+)*$/.test(names[0]);
  if (!valid) {
    console.error(USAGE);
    return 2;
  }
  try {
    if (verb === 'list') list();
    else verbs[verb](names[0], opts);
    return 0;
  } catch (err) {
    console.error(`change: ${err instanceof Refusal ? err.message : String(err.message).split('\n')[0]}`);
    return 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  process.exitCode = main(process.argv.slice(2));
}
