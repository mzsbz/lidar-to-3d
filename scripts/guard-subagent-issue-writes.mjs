#!/usr/bin/env node
// PreToolUse hook (matcher: Bash): subagents never write GitHub issues.
//
// Issue writes are parent-session-only and user-authorized. Subagents stage
// what they would write (a numbered `.raise/<NN>-verdict.json` and
// `<NN>-body.md` pair for a raise verdict, issue-body.md for a tracking-issue
// body) and the parent runs the write. The rails say so in prose; this hook is
// what makes it hold.
//
// Claude Code puts `agent_id` and `agent_type` in the hook payload for a
// subagent's tool call and omits both for the parent session, so the parent is
// never judged here. For a subagent, every simple command in the Bash string is
// checked (chains, pipes, `bash -c`, `eval`, and `$(...)` / backtick
// substitutions included) for:
//   - `gh` / `gh-axi` `issue <create|edit|comment|close|...>`
//   - `gh api` writes to an `issues` endpoint, and GraphQL issue mutations
//   - the raise gate, `scripts/raise-issue.mjs` (dry runs included)
//   - `scripts/change.mjs finish`, which closes the tracking issue
//
// Words inside quotes are arguments, not commands, so a search such as
// `rg "gh issue create" docs` passes. Input the hook cannot parse is allowed:
// a broken guard must never block every tool call. It stops habits and
// accidents, not a command built to get past it.

import { readFileSync } from 'node:fs';

const ISSUE_VERBS = new Set([
  'create', 'new', 'edit', 'comment', 'close', 'reopen', 'delete',
  'transfer', 'lock', 'unlock', 'pin', 'unpin', 'develop',
]);
const SHELLS = new Set(['bash', 'sh', 'zsh', 'dash']);
const WRAPPERS = new Set([
  'npx', 'bunx', 'exec', 'command', 'env', 'sudo', 'time', 'timeout', 'nice', 'nohup', 'xargs',
]);
const KEYWORDS = new Set(['if', 'then', 'elif', 'else', 'while', 'until', 'do', '!', '{']);
const RUNTIMES = new Set(['node', 'bun', 'deno']);
/** Programs to look for behind a wrapper. The guarded scripts are not listed: as
 *  a wrapper's argument they are usually a file being linted or searched. */
const JUDGED = new Set([...SHELLS, ...RUNTIMES, 'eval', 'gh', 'gh-axi']);
const HTTP_METHODS = new Set(['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD']);
const GH_API_VALUE_FLAGS = new Set([
  '-X', '--method', '-H', '--header', '-f', '--raw-field', '-F', '--field',
  '--input', '-q', '--jq', '-t', '--template', '--hostname', '-p', '--preview', '--cache',
]);
const GH_API_BODY_FLAG = /^(-[fF]|--(raw-)?field(=|$)|--input(=|$))/;
const GRAPHQL_ISSUE_WRITE = /\bmutation\b[^]*\b(\w*Issue\w*|addComment)\s*\(/;

/** The text as the shell reads it: a heredoc's body is data, not commands, and a
 *  backslash at a line's end joins it to the next. Kept from a heredoc is what
 *  the shell does run: a script fed to a shell, and the substitutions in a body
 *  whose delimiter is not quoted. */
function shellText(src) {
  return src
    .replace(/^(.*?)<<-?[ \t]*(['"]?)(\w+)\2(.*\n)((?:[^]*?\n)?)\t*\3(?=\n|$)/gm, (all, before, quote, _tag, after, body) => {
      const toShell = /(^|[\s;&|(/])(ba|z|da)?sh(\s+(-\S+|\w+))*\s*$/.test(before) || /\|\s*(\S*\/)?(ba|z|da)?sh\b/.test(after);
      if (toShell) return all;
      const runs = quote ? [] : body.match(/(?<!\\)(`[^`]*`|\$\((?:[^()]|\([^()]*\))*\))/g) ?? [];
      return before + after + runs.join('\n');
    })
    .replace(/\\\r?\n/g, '');
}

/** Split a shell string into simple commands (argv arrays) plus the command
 *  strings nested in substitutions, which the shell also runs. */
export function parseShell(source) {
  const src = shellText(source);
  const commands = [];
  const nested = [];
  let argv = [];
  let word = null;
  const endWord = () => { if (word !== null) { argv.push(word); word = null; } };
  const endCommand = () => { endWord(); if (argv.length) commands.push(argv); argv = []; };

  // Returns the index just past the `)` that balances the `$(` opening at i.
  const captureParen = (i) => {
    let depth = 1;
    let j = i;
    let quote = null;
    while (j < src.length && depth > 0) {
      const c = src[j];
      if (quote) { if (c === quote) quote = null; else if (c === '\\' && quote === '"') j++; }
      else if (c === "'" || c === '"') quote = c;
      else if (c === '(') depth++;
      else if (c === ')') depth--;
      j++;
    }
    nested.push(src.slice(i, depth === 0 ? j - 1 : j));
    return j;
  };
  const captureBacktick = (i) => {
    const end = src.indexOf('`', i);
    const stop = end === -1 ? src.length : end;
    nested.push(src.slice(i, stop));
    return stop + 1;
  };

  let i = 0;
  while (i < src.length) {
    const c = src[i];
    if (c === "'") {
      const end = src.indexOf("'", i + 1);
      const stop = end === -1 ? src.length : end;
      word = (word ?? '') + src.slice(i + 1, stop);
      i = stop + 1;
    } else if (c === '"') {
      word = word ?? '';
      i++;
      while (i < src.length && src[i] !== '"') {
        if (src[i] === '\\' && i + 1 < src.length) { word += src[i + 1]; i += 2; }
        else if (src[i] === '$' && src[i + 1] === '(') { i = captureParen(i + 2); }
        else if (src[i] === '`') { i = captureBacktick(i + 1); }
        else { word += src[i]; i++; }
      }
      i++;
    } else if (c === '\\') {
      word = (word ?? '') + (src[i + 1] ?? '');
      i += 2;
    } else if (c === '$' && src[i + 1] === '(') {
      word = word ?? '';
      i = captureParen(i + 2);
    } else if (c === '`') {
      word = word ?? '';
      i = captureBacktick(i + 1);
    } else if (c === '#' && word === null) {
      const end = src.indexOf('\n', i);
      i = end === -1 ? src.length : end;
    } else if (';&|\n()'.includes(c)) {
      endCommand();
      i++;
    } else if (/\s/.test(c)) {
      endWord();
      i++;
    } else {
      word = (word ?? '') + c;
      i++;
    }
  }
  endCommand();
  return { commands, nested };
}

const basename = (p) => p.slice(p.lastIndexOf('/') + 1);
/** The program a word names: no directory, no `@version`. */
const program = (w) => basename(w).replace(/@.*$/, '');
const isAssignment = (w) => /^[A-Za-z_][A-Za-z0-9_]*=/.test(w);

/** The HTTP method a `gh api` call names, in any spelling, or null. */
function apiMethod(argv, first) {
  if (first && HTTP_METHODS.has(first.word)) return first.word; // gh-axi: `api POST <path>`
  for (let k = 0; k < argv.length; k++) {
    if (argv[k] === '-X' || argv[k] === '--method') return (argv[k + 1] ?? '').toUpperCase();
    const joined = argv[k].match(/^(?:-X=?|--method=)(.+)$/);
    if (joined) return joined[1].toUpperCase();
  }
  return null;
}

/** First non-flag word at or after `from`, skipping values of `valueFlags`. */
function positional(argv, from, valueFlags = new Set()) {
  for (let k = from; k < argv.length; k++) {
    const w = argv[k];
    if (valueFlags.has(w)) { k++; continue; }
    if (w.startsWith('-')) continue;
    return { word: w, at: k };
  }
  return null;
}

/** The issue writes one simple command performs: `gate`, `api`, or a verb. */
function writesIn(argv, depth) {
  const start = argv.findIndex((w) => !isAssignment(w) && !KEYWORDS.has(w));
  if (start === -1) return [];
  const a = argv.slice(start);
  const prog = program(a[0]);

  // A wrapper's own options take values (`timeout -k 5 30`, `xargs -n 1`), so
  // judge from every word that could be the program it runs.
  if (WRAPPERS.has(prog)) {
    return a.flatMap((w, k) => (k > 0 && JUDGED.has(program(w)) ? writesIn(a.slice(k), depth) : []));
  }

  if (SHELLS.has(prog)) {
    const flag = a.findIndex((w, k) => k > 0 && /^-[a-z]*c[a-z]*$/.test(w));
    return flag !== -1 && a[flag + 1] !== undefined ? writesInString(a[flag + 1], depth + 1) : [];
  }
  if (prog === 'eval') return writesInString(a.slice(1).join(' '), depth + 1);

  const script = RUNTIMES.has(prog) ? positional(a, 1) : { word: a[0], at: 0 };
  const scriptName = script ? basename(script.word) : '';
  if (scriptName === 'raise-issue.mjs') return ['gate'];
  if (scriptName === 'change.mjs') return a[script.at + 1] === 'finish' ? ['finish'] : [];

  if (prog !== 'gh' && prog !== 'gh-axi') return [];
  const group = positional(a, 1, new Set(['-R', '--repo']));
  if (!group) return [];
  if (group.word === 'issue') {
    const verb = positional(a, group.at + 1, new Set(['-R', '--repo']));
    return verb && ISSUE_VERBS.has(verb.word) ? [verb.word] : [];
  }
  if (group.word === 'api') {
    const first = positional(a, group.at + 1, GH_API_VALUE_FLAGS);
    const endpoint = first && HTTP_METHODS.has(first.word) ? positional(a, first.at + 1, GH_API_VALUE_FLAGS) : first;
    if (!endpoint) return [];
    if (endpoint.word === 'graphql') return a.some((w) => GRAPHQL_ISSUE_WRITE.test(w)) ? ['api'] : [];
    if (!/(^|\/)issues(\/|\?|$)/.test(endpoint.word)) return [];
    const method = apiMethod(a, first);
    if (method ? method !== 'GET' && method !== 'HEAD' : a.some((w) => GH_API_BODY_FLAG.test(w))) return ['api'];
  }
  return [];
}

function writesInString(src, depth = 0) {
  if (depth > 8) return [];
  const { commands, nested } = parseShell(src);
  return [
    ...commands.flatMap((argv) => writesIn(argv, depth)),
    ...nested.flatMap((s) => writesInString(s, depth + 1)),
  ];
}

const STAGE_REASON =
  'Subagents never write GitHub issues; issue writes are parent-session-only and user-authorized. ' +
  'Stage the write instead (a numbered .raise/<NN>-verdict.json and .raise/<NN>-body.md pair for a raise verdict, per the raise rail\'s step 5; issue-body.md for a tracking-issue body), ' +
  'name the paths in your report, and let the parent run it.';

/** The deny reason for this payload, or null when the call may proceed. */
export function judge(payload) {
  if (!payload || payload.tool_name !== 'Bash' || !payload.agent_id) return null;
  const command = payload.tool_input?.command;
  if (typeof command !== 'string') return null;
  return writesInString(command).length ? STAGE_REASON : null;
}

function main() {
  let payload;
  try {
    payload = JSON.parse(readFileSync(0, 'utf8'));
  } catch {
    return;
  }
  const reason = judge(payload);
  if (!reason) return;
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: {
      hookEventName: 'PreToolUse',
      permissionDecision: 'deny',
      permissionDecisionReason: reason,
    },
  }) + '\n');
}

main();
