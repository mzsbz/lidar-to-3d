#!/usr/bin/env node
// Rails check: every live capability spec's `## Purpose` section must carry real
// prose — not the archive scaffolder's placeholder, not nothing.
//
// This is the runnable half of `meta-spec-format > Purpose section content`,
// which forbids a Purpose that "consists solely of placeholder text such as
// `TBD`, `tbd`, `TODO`, or `Update Purpose after archive`". `openspec validate
// --strict` does not catch placeholder content; before this gate existed the
// rule was review-enforced and 41 unfilled Purposes accumulated.
//
// The check is deliberately scoped to the mechanically decidable half:
// placeholder-ness, never prose quality. Whether a non-placeholder Purpose is
// WELL WRITTEN remains a code-review property.
//
// It tests the CONTENT OF THE `## Purpose` SECTION, not the presence of the
// placeholder string anywhere in the file — `meta-spec-format` itself quotes the
// placeholder verbatim inside a scenario that documents the prohibition, and
// that quotation is correct.
//
// Scope: <root>/openspec/specs/*/spec.md. Delta specs under
// openspec/changes/** (including openspec/changes/archive/**) are OUT of scope:
// they carry delta headers and no Purpose section by design.
//
// Exit 1 with one `file:line` diagnostic per offender; exit 0 when clean.
//
// Usage:
//   node scripts/check-spec-purpose.mjs           # this repo
//   node scripts/check-spec-purpose.mjs <root>    # an alternate tree (tests)

import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const DEFAULT_ROOT = fileURLToPath(new URL('..', import.meta.url));

/** A top-level `## Heading` line (`###` and deeper are not section boundaries). */
const H2_RE = /^##(?!#)\s*(.*)$/;

/**
 * Placeholder markers, matched against the WHOLE Purpose body (after stripping
 * markdown emphasis/quoting noise), never as a substring of real prose.
 */
const PLACEHOLDER_RE =
  /^(tbd|todo)\b|^update purpose after archive\b|\bupdate purpose after archive\.?$/i;

/**
 * Locate the `## Purpose` section and return
 * `{ line, body }` — the 1-based line number of the section's first body line
 * (falling back to the heading line when the section is empty) and the body text
 * between the heading and the next `##` heading. Returns null when there is no
 * `## Purpose` heading at all.
 */
function purposeSection(lines) {
  const start = lines.findIndex((l) => {
    const m = H2_RE.exec(l);
    return m && m[1].trim().toLowerCase() === 'purpose';
  });
  if (start === -1) return null;

  const bodyLines = [];
  let firstBodyIdx = -1;
  for (let i = start + 1; i < lines.length; i++) {
    if (H2_RE.test(lines[i])) break;
    if (firstBodyIdx === -1 && lines[i].trim() !== '') firstBodyIdx = i;
    bodyLines.push(lines[i]);
  }
  return {
    line: (firstBodyIdx === -1 ? start : firstBodyIdx) + 1,
    body: bodyLines.join('\n').trim(),
  };
}

/** Returns a reason string when the Purpose is non-conforming, else null. */
function purposeViolation(section) {
  if (section === null) return 'no `## Purpose` section';
  if (section.body === '') return '`## Purpose` section is empty';
  // Strip surrounding quotes/emphasis so `"TBD ..."` is still recognised.
  const normalized = section.body.replace(/^[\s>"'*_`-]+/, '').trim();
  if (PLACEHOLDER_RE.test(normalized)) {
    return '`## Purpose` is placeholder text, not an authored Purpose';
  }
  return null;
}

/** Every live capability spec under <root>/openspec/specs/*​/spec.md. */
function liveSpecFiles(root) {
  const specsDir = join(root, 'openspec', 'specs');
  if (!existsSync(specsDir)) return [];
  const files = [];
  for (const ent of readdirSync(specsDir, { withFileTypes: true })) {
    if (!ent.isDirectory()) continue;
    const spec = join(specsDir, ent.name, 'spec.md');
    if (existsSync(spec)) files.push(spec);
  }
  return files.sort();
}

function main() {
  const root = process.argv[2] ? process.argv[2] : DEFAULT_ROOT;
  const files = liveSpecFiles(root);
  if (files.length === 0) {
    console.log('check-spec-purpose: no capability specs found — OK');
    process.exit(0);
  }

  const offenders = [];
  for (const abs of files) {
    const lines = readFileSync(abs, 'utf8').split(/\r?\n/);
    const section = purposeSection(lines);
    const reason = purposeViolation(section);
    if (reason) {
      offenders.push({
        file: relative(root, abs).replace(/\\/g, '/'),
        line: section === null ? 1 : section.line,
        reason,
      });
    }
  }

  if (offenders.length === 0) {
    console.log(
      `check-spec-purpose: ${files.length} capability spec(s) — every Purpose is authored prose. OK`,
    );
    process.exit(0);
  }

  console.error(`check-spec-purpose: ${offenders.length} spec(s) with a missing or placeholder Purpose:\n`);
  for (const o of offenders) {
    console.error(`  ${o.file}:${o.line}: ${o.reason}`);
  }
  console.error(
    '\nEach listed spec needs an authored Purpose — one to three sentences naming ' +
      'what the capability defines and why it exists. The spec-format capability ' +
      'documents the rule and carries a conforming example.',
  );
  process.exit(1);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) main();
