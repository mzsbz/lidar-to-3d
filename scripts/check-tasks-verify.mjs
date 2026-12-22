#!/usr/bin/env node
// Rails check: every UNCHECKED task in an active OpenSpec change's tasks.md must
// carry an associated `Verify:` clause that names a runnable command.
//
// This enforces the durable `rules.tasks` convention in openspec/config.yaml:
// "Every task ends with a one-line `Verify:` clause naming the concrete command
// to run or observation to make that proves it done." A task with no runnable
// check is not finishable.
//
// Scope: openspec/changes/*/tasks.md, EXCLUDING openspec/changes/archive/**.
// The `Verify:` clause may sit on the task's own bullet or on a more-indented
// continuation / sub-bullet beneath it.
//
// Exit 1 with file:line diagnostics on any violation; exit 0 when clean or when
// there are no active changes.
//
// Usage:
//   node scripts/check-tasks-verify.mjs

import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const REPO_ROOT = fileURLToPath(new URL('..', import.meta.url));
const CHANGES_DIR = join(REPO_ROOT, 'openspec', 'changes');

/** Matches a markdown task checkbox line, capturing indent and checked state. */
const TASK_RE = /^(\s*)-\s+\[([ xX])\]\s?(.*)$/;
/** A `Verify:` label (case-insensitive), tolerating leading text on the line. */
const VERIFY_RE = /\bverify\s*:/i;
/** Common command names. Ones that are also English words (go, make, just) are
 *  left out: those need backticks. */
const COMMAND_RE =
  /\b(npm|npx|node|openspec|git|tsc|vitest|eslint|pnpm|yarn|bun|deno|start-server-and-test|uv|uvx|python|pytest|ruff|pyright|poetry|cargo|dotnet|mvn|gradle|nix|sh)\b/;
/** Backtick-wrapped inline code, treated as a named command. */
const BACKTICK_RE = /`[^`]+`/;

/** True when a `Verify:` clause's trailing text names something runnable. */
function namesCommand(text) {
  return COMMAND_RE.test(text) || BACKTICK_RE.test(text);
}

/** Leading-whitespace width of a line. */
function indentOf(line) {
  const m = /^(\s*)/.exec(line);
  return m ? m[1].length : 0;
}

/**
 * Collect the block of lines that belong to a task at `startIdx`: the task line
 * plus following, more-indented continuation / sub-bullet lines. A deeper
 * checkbox is its own task and terminates the block; blank lines are skipped
 * (they do not terminate a block).
 */
function collectBlock(lines, startIdx, taskIndent, firstText) {
  const block = [firstText];
  for (let j = startIdx + 1; j < lines.length; j++) {
    const next = lines[j];
    if (next.trim() === '') continue; // blank: keep scanning
    if (/^\s*#/.test(next)) break; // heading ends the block
    if (TASK_RE.test(next)) break; // another checkbox is its own task
    if (indentOf(next) <= taskIndent) break; // sibling / parent content
    block.push(next); // deeper continuation belongs to this task
  }
  return block.join('\n');
}

/** Returns an array of { line, reason, text } violations for one tasks.md. */
function checkFile(absPath) {
  const lines = readFileSync(absPath, 'utf8').split(/\r?\n/);
  const violations = [];
  for (let i = 0; i < lines.length; i++) {
    const m = TASK_RE.exec(lines[i]);
    if (!m) continue;
    const checked = m[2] !== ' ';
    if (checked) continue; // only unchecked tasks are gated

    const taskIndent = m[1].length;
    const taskText = m[3].trim();
    const block = collectBlock(lines, i, taskIndent, m[3]);

    const vm = VERIFY_RE.exec(block);
    if (!vm) {
      violations.push({ line: i + 1, reason: 'missing `Verify:` clause', text: taskText });
      continue;
    }
    const after = block.slice(vm.index + vm[0].length);
    if (!namesCommand(after)) {
      violations.push({
        line: i + 1,
        reason: '`Verify:` clause names no runnable command',
        text: taskText,
      });
    }
  }
  return violations;
}

function activeChangeTaskFiles() {
  if (!existsSync(CHANGES_DIR)) return [];
  const files = [];
  for (const ent of readdirSync(CHANGES_DIR, { withFileTypes: true })) {
    if (!ent.isDirectory() || ent.name === 'archive') continue;
    const tasks = join(CHANGES_DIR, ent.name, 'tasks.md');
    if (existsSync(tasks)) files.push(tasks);
  }
  return files;
}

function main() {
  const files = activeChangeTaskFiles();
  if (files.length === 0) {
    console.log('check-tasks-verify: no active changes with tasks.md — OK');
    process.exit(0);
  }

  let total = 0;
  const allViolations = [];
  for (const abs of files) {
    const violations = checkFile(abs);
    total += violations.length;
    for (const v of violations) {
      allViolations.push({ file: relative(REPO_ROOT, abs).replace(/\\/g, '/'), ...v });
    }
  }

  if (total === 0) {
    console.log(`check-tasks-verify: ${files.length} active change(s) — every unchecked task has a runnable Verify: clause. OK`);
    process.exit(0);
  }

  console.error(`check-tasks-verify: ${total} unchecked task(s) missing a runnable Verify: clause:\n`);
  for (const v of allViolations) {
    console.error(`  ${v.file}:${v.line}: ${v.reason}`);
    console.error(`    task: ${v.text}`);
  }
  console.error(
    '\nEvery unchecked task needs a `Verify:` clause naming a runnable command ' +
      '(see rules.tasks in openspec/config.yaml).',
  );
  process.exit(1);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) main();
