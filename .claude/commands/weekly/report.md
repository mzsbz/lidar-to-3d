---
name: "Weekly: Change Report"
description: "Generate the what-changed-this-week report with week-over-week metrics tracked in docs/reports/weekly/metrics.jsonl"
category: Workflow
tags: [reporting, weekly]
---

Produce the weekly change report: what landed this week, how it compares to previous weeks, and where the open threads moved.

**Input**: none. Runs against current `main`.

**Window**: read the last line of `docs/reports/weekly/metrics.jsonl`; the window is from that line's `date` to today. **Bootstrap**: if the file is missing or empty, use a window of the last 7 days and render every "Last week" / "Δ" cell as `—`.

**Gather** (all read-only):

- `git log --since=<windowStart> --oneline` — commit count; the land commits (`land <change-name> (#NN)`) identify changes merged.
- `npx -y gh-axi search prs "merged:>=<windowStart>"` — PRs merged (repo inferred from cwd; the `merged:` qualifier already scopes to merged PRs; output rows carry number + title).
- New dated dirs in `openspec/changes/archive/` within the window — changes archived.
- `git log --since=<windowStart> --name-only -- openspec/specs/ | grep -oP 'openspec/specs/[^/]+' | sort -u` — specs touched.
- `git diff --shortstat $(git rev-list -1 --before=<windowStart> main)..HEAD` — LOC added/removed.
- `docs/HANDOFF.md` — current "as of #NN", cross-arc sequencing changes this window (diff against the window-start version via `git show`).
- `docs/CLOSED.md` — arcs closed and topics dropped in the window; ordinary changes are in `openspec/changes/archive/` instead (same `git show` diff against the window-start version).
- **Open/parked effort counts (structural, not prose-parsed):** `ls docs/arcs/open/` for the directory list; for each, read its `arc.md`'s `status:` field — `parked` counts separately from the rest (`exploring`/`mapped`/`filling`). Efforts opened/closed this window: diff `docs/arcs/open/` and `docs/arcs/closed/` against the window-start tree via `git show <window-start-sha>:docs/arcs` (or `git log --since=<windowStart> --diff-filter=AD --name-only -- docs/arcs/`). This reads committed state only, so uncommitted prose edits cannot skew the count.
- **Per-arc amendment count (map-then-fill doctrine metric):** for each open arc with a `map.md`, read its `arc.md`'s `amendments:` field.
- An `arc.md` whose `status:` field doesn't parse or falls outside the vocabulary is not a report-blocking error here — it surfaces as a hygiene finding (see `hygiene.md`); note it in the report's highlights if it affects a count.
- This week's `docs/reports/weekly/YYYY-MM-DD-hygiene.md` if one exists — findings count and any scaffolded change name.
- <!-- FILL IN: project quality metrics for the window — e.g. the `npm test` summary line for total test count, `npm run lint` error/warning counts, coverage, bundle size. Each one added here must also become a field in the jsonl line below. -->

**Append one line to `docs/reports/weekly/metrics.jsonl`** (append, never rewrite prior lines):

```json
{"date":"YYYY-MM-DD","mainPost":NN,"windowSinceDate":"YYYY-MM-DD","commits":N,"prsMerged":N,"changesArchived":N,"specsTouched":N,"locAdded":N,"locRemoved":N,"arcsOpen":N,"arcsParked":N,"arcsClosed":N,"arcAmendmentsTotal":N,"hygieneFindings":N,"hygieneChangeScaffolded":"name-or-null"}
```

<!-- FILL IN: add one jsonl field per project quality metric gathered above (e.g. "testCount":N,"lintErrors":N,"lintWarnings":N). Fields are append-only — never rename or drop one, or the week-over-week table loses its history. -->

`arcsOpen` counts `docs/arcs/open/` directories with `status:` in `exploring|mapped|filling`; `arcsParked` counts `status: parked` separately; `arcsClosed` counts directories that moved into `docs/arcs/closed/` this window; `arcAmendmentsTotal` sums every open mapped arc's `amendments:` field. Use `null` for hygiene fields when no hygiene report exists this week. If a field's counting basis ever changes, record the switch in `docs/reports/weekly/README.md` rather than silently reinterpreting old lines.

**Write `docs/reports/weekly/YYYY-MM-DD-report.md`**:

- Header bullets: week ending, `main` post-#NN, window start, commits in window.
- **Week over week** table: `Metric | This week | Last week | Δ` — rows are the numeric jsonl fields; "Last week" comes from the previous jsonl line.
- **Trend** (only when ≥3 jsonl lines exist): 1–3 sentences on direction — velocity (commits/changes), test growth, lint drift, thread churn. Call out reversals, not steady state.
- **Highlights**: 3–6 bullets — the changes that landed and why they matter (read their archived proposals for intent, don't just restate titles), thread movement in `docs/CLOSED.md` and HANDOFF, and a link to this week's hygiene report if present.

Insight bar: the highlights should tell someone who was away all week what actually changed in the product and its architecture, not enumerate commits.

**Wrap-up**: commit the report + metrics line on a branch `weekly/report-YYYY-MM-DD` and open a PR. Do not push to `main`. This command edits nothing except the new report file and the appended jsonl line.
