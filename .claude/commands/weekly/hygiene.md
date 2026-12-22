---
name: "Weekly: Hygiene Sweep"
description: "Scan the repo for cruft and drift, write a findings report, and scaffold an OpenSpec change when there is an actionable cluster"
category: Workflow
tags: [hygiene, maintenance, weekly]
---

Sweep the repo for accumulated cruft, report everything found, and fix nothing directly. Reporting and fixing are deliberately separated: the sweep's only output is a findings report, and any fix travels through the normal change pipeline so it gets a proposal, a spec sweep, and a Verify clause.

**Input**: none. Runs against current `main`; if the working tree is dirty, stop and say so.

**Scan categories** — sweep all nine; record "clean" explicitly for empty ones:

1. **Stale files** — scripts, components, and assets with zero inbound references: grep each script filename across the repo; grep each component filename for importers; look for one-off capture/experiment scripts whose branch has landed and archived.
2. **Manifest integrity** — in every package's manifest (`package.json`, `pyproject.toml`, `Cargo.toml`, …): entry points name paths that exist; dependencies used in source but not declared; development dependencies with no usage.
3. **Duplicate utilities** — the same small helper implemented in more than one workspace (grep for suspiciously named local helpers: case converters, formatters, clamps).
4. **Filename-convention outliers** — kebab-case files where the surrounding directory uses camelCase, or vice versa.
5. **Debug residue** — stray `console.log` in source (not tests/scripts); committed `.only`/`.skip` in test files.
6. **Baseline health** — run `sh scripts/project.sh gates` and record error/warning/failure counts. Any red is a finding (name whether it's pre-existing).
7. **Stale HANDOFF + arc staleness** — in `docs/HANDOFF.md`: the "as of DATE, `main` post-#NN" line behind the latest archived change; an "Open arcs" table row pointing at a directory that no longer exists under `docs/arcs/open/`; an open arc directory under `docs/arcs/open/` with no corresponding row in the table; closed-thread narrative accreting in `docs/HANDOFF.md` instead of `docs/CLOSED.md` (close bullets appended where the posture should be rewritten in place). Per-arc: every `docs/arcs/open/*/arc.md` and `docs/arcs/closed/*/arc.md` opens with a `status:` field whose value is one of `exploring | mapped | filling | parked | closed` (closed dirs must be `closed`) — a missing or out-of-vocabulary value is a malformed-header finding (`meta-docs-organization`).
8. **Unreferenced docs** — files under `docs/` (excluding `docs/reports/`) with no inbound link from `docs/HANDOFF.md` or any other doc. Sweep includes `docs/arcs/` (an arc's own files link from its `arc.md`, but the arc directory itself must be linked from `docs/HANDOFF.md`'s open-arcs table or from a `docs/arcs/closed/` predecessor/successor pointer) and `docs/architecture/` (a normative doc with zero inbound links from specs, CLAUDE.md, or other docs is a candidate for reclassification, per `meta-docs-organization`).
9. **Resolved openspec issue files** — issue/notes files under `openspec/` describing problems that have since been fixed.

**Out of scope** (never flag): `openspec/changes/archive/`, `CHANGELOG.md`, `openspec/deferred/`, unused-export pruning, large refactors. Use manual grep scans, not knip/depcheck — if manual scanning proves noisy over several weeks, propose adding a tool via the change pipeline instead of ad-hoc.

**Output**: write `docs/reports/weekly/YYYY-MM-DD-hygiene.md`:

- Header bullets: date, `main` post-#NN (latest landed PR), categories scanned, total findings, actionable count.
- One table per non-clean category: `Finding | Location | Actionable?` — "Actionable" means a concrete source/spec fix; doc-staleness and triage-needed items are `no (triage)`.
- A closing "Clean categories" line listing the empty ones.

This command NEVER edits source, specs, or docs other than creating the report file. After the sweep, `git status` must show only the new report.

**Scaffolding**: if there is a coherent cluster of actionable findings (≥1 concrete source/spec fix), state the cluster, then invoke `/opsx:propose` with the name `weekly-hygiene-YYYY-MM-DD`, scoped to exactly the actionable findings. Doc-staleness findings are never scaffolded — flag them in the report for manual triage. If nothing is actionable, say so and stop.

**Wrap-up**: commit the report on a branch `weekly/hygiene-YYYY-MM-DD` and open a PR with the findings summary as the body. Do not push to `main`.
