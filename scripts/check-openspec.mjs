#!/usr/bin/env node
// Rails check: OpenSpec is a version this harness supports, with its skills installed.
//
// The opsx commands run on OpenSpec's own skills. harness.manifest.json records,
// under `openspec`, the supported version range (`cli`) and the release the
// harness was last exercised on (`tested`). This checks that the CLI is in that
// range and that its skills are installed in the project.
//
// Usage: node scripts/check-openspec.mjs   (exit 0 = supported, 1 = not)
//
// Run by `change.mjs start` and `harness-sync update`. Not part of the pre-push
// hook or the Rails workflow: CI has no OpenSpec CLI. Node built-ins only.

import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const DEFAULT_ROOT = fileURLToPath(new URL('..', import.meta.url));

/** The OpenSpec skills the opsx commands load. */
const SKILLS = ['openspec-explore', 'openspec-propose', 'openspec-apply-change', 'openspec-archive-change', 'openspec-sync-specs'];

/** "1.5.0", "v2.4.1", "openspec 1.6.0-beta.1" → [major, minor, patch], or null. */
export function parseVersion(text) {
  const m = String(text).match(/(\d+)\.(\d+)\.(\d+)/);
  return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
}

function compare(a, b) {
  for (let i = 0; i < 3; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1;
  return 0;
}

/**
 * True when `version` meets every comparator in `range`. A range is
 * space-separated comparators (>=, >, <=, <, =), all of which must hold.
 * Throws on a comparator it cannot read, so a typo in the manifest is loud.
 */
export function satisfies(version, range) {
  const v = parseVersion(version);
  if (!v) throw new Error(`unreadable version: ${version}`);
  return range
    .trim()
    .split(/\s+/)
    .every((part) => {
      const m = part.match(/^(>=|<=|>|<|=)?(\d+\.\d+\.\d+)$/);
      if (!m) throw new Error(`unreadable range comparator: ${part}`);
      const c = compare(v, parseVersion(m[2]));
      switch (m[1] ?? '=') {
        case '>=': return c >= 0;
        case '<=': return c <= 0;
        case '>': return c > 0;
        case '<': return c < 0;
        default: return c === 0;
      }
    });
}

export function main(root = DEFAULT_ROOT) {
  const manifestPath = join(root, 'harness.manifest.json');
  if (!existsSync(manifestPath)) {
    console.error(`check-openspec: no harness.manifest.json in ${root}`);
    return 1;
  }
  const spec = JSON.parse(readFileSync(manifestPath, 'utf8')).openspec;
  if (!spec?.cli) {
    console.log('check-openspec: the manifest declares no OpenSpec range; nothing to check. OK');
    return 0;
  }

  let raw;
  try {
    raw = execFileSync('openspec', ['--version'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
  } catch (err) {
    console.error('check-openspec: could not run `openspec --version` — is the OpenSpec CLI installed and on PATH?');
    console.error(`  ${err.code === 'ENOENT' ? 'openspec: command not found' : String(err.message).split('\n')[0]}`);
    console.error(`  Install a supported release: npm i -g @fission-ai/openspec@${spec.tested}`);
    return 1;
  }
  const version = parseVersion(raw);
  if (!version) {
    console.error(`check-openspec: could not read a version from \`openspec --version\`: ${raw.trim()}`);
    return 1;
  }
  const shown = version.join('.');

  if (satisfies(shown, spec.cli)) {
    const missing = SKILLS.filter((s) => !existsSync(join(root, '.claude', 'skills', s, 'SKILL.md')));
    if (missing.length) {
      console.error(`check-openspec: OpenSpec skills are not installed in this project: ${missing.join(', ')}`);
      console.error('  Install and commit them: openspec config profile core && openspec init --tools claude --scope project');
      return 1;
    }
    console.log(`check-openspec: openspec ${shown} is within the supported range ${spec.cli}. OK`);
    return 0;
  }
  console.error(`check-openspec: openspec ${shown} is outside the supported range ${spec.cli}.`);
  console.error(`  Install a supported release: npm i -g @fission-ai/openspec@${spec.tested}`);
  return 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exit(main());
}
