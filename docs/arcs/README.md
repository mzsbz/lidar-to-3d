# `docs/arcs/` — directory-per-effort, lifecycle as location

Every multi-change effort (arc, exploration, or parked thread) is recorded as exactly one directory here: `docs/arcs/open/<name>/` while live, moved to `docs/arcs/closed/<close-date>-<name>/` (date = close date, `YYYY-MM-DD`) when it closes. An effort's whole record — status, map, explorations — lives inside its own directory; it is never split across `docs/HANDOFF.md` prose, `docs/reports/`, and the OpenSpec archive. One writer per arc: parallel work on different arcs never touches a shared file.

## Directory members

- **`arc.md`** — required. Opens with a fixed header block, then the working state (checklist, decisions log pointers, next step). This is the file the apply/archive rails update when a slice lands.
- **`map.md`** — for mapped arcs: the pinned map with its amendment log (see "Building an arc" below).
- **`design-<system>.md`** — one per system the arc builds: the system's whole rule set, settled in one sitting before its first change (see "Building an arc" below).
- **`exploration.md`** (or several, date-prefixed) — pre-map thinking.

## `arc.md` header fields

```
status: exploring | mapped | filling | parked | closed
opened: YYYY-MM-DD
closed: YYYY-MM-DD        (closed arcs only)
map: map.md               (mapped arcs only, when a map.md exists)
amendments: <int>         (mapped arcs only — dated map amendment count)
```

The block is parsed, not merely conventional, so its shape is a rule rather than a house style:

1. **`status:` is line 1**, and its value is exactly one bare vocabulary token from the list below — no title or heading above it, no bold, no capitalization change, no parenthetical qualifier, no trailing prose.
2. **The block runs from line 1 to the first blank line**, and every line in it is a `key: value` pair.
3. **No key appears twice.** A repeated key leaves that field with no single value — the same unparseable state as prose inside the block.
4. **`opened:` is required**, as a real ISO `YYYY-MM-DD` calendar date. Well-shaped impossibilities (`2026-02-30`, `2026-13-01`) are rejected; real leap days are not.
5. **Status and directory agree in both directions** — an `arc.md` under `docs/arcs/closed/` carries `status: closed` and a real ISO-dated `closed:`, and one under `docs/arcs/open/` never carries `status: closed`, because closing an effort moves its directory.
6. **`amendments:`, when present, is an integer** — the bare count, with the accounting in the body or the map's amendment log.
7. **Extra keys are permitted.** The fields above are a minimum, not a closed set, so an arc may record additional single-line facts (`disposition: graduated`, say) in its header.

Everything that does not fit a bare `key: value` line — close narrative, disposition rationale, build history, amendment accounting — belongs in the file body below the block, never inside a field's value.

`scripts/check-arc-status.mjs` is the gate: it validates every `arc.md` under `docs/arcs/` against those rules and runs unconditionally in the Rails workflow, so a malformed header fails the pull request that introduces it. The rule exists because the header is read by machine — the weekly report derives its open/parked effort counts and per-arc amendment counts from these fields and from the directory listing of `docs/arcs/open/`, never by parsing prose sections, and a header it cannot parse is a metric it gets silently wrong. The normative statement lives in `openspec/specs/meta-docs-organization`.

## Status vocabulary

- **`exploring`** — a proto-arc; pre-map thinking, nothing ratified.
- **`mapped`** — the whole target model is ratified and pinned in `map.md`, decomposition not yet underway.
- **`filling`** — the skeleton has landed; interior fills are in progress per the map.
- **`parked`** — exploration complete but not scheduled; no active work.
- **`closed`** — the effort is done (completed, abandoned, or absorbed); its directory has moved to `docs/arcs/closed/`.

## Building an arc — map, system designs, fills

Arcs (multi-change efforts) are built broad-strokes-first, never by incremental expansion into unbuilt areas. The map, a system design and a fill each own a different thing: a map sitting cannot settle each system's rules or the list of shared shapes each fill will touch, and a map asked to hold them is amended at every fill.

- **Map before slice one, and the map holds only the structural model.** An arc opens with a mapping pass: the kinds of thing the arc is built from, how they relate, the module boundaries, the regions, and which region owns which shared shape (shared types, wire schemas, seam interfaces) — ratified in one sitting and pinned in the arc's `map.md` under `docs/arcs/open/<name>/`. All of the arc's open structural decisions are decided at the map, together, not deferred to per-slice proposals. The map does not hold the rules of any one system, how a fill is cut into changes, or a list of the shared shapes each fill will touch. Plan structure ahead; iterate behavior inside planned structure — behavioral (empirical) uncertainty never justifies structural incrementalism.
- **Skeleton lands first, as one change.** Spine types, seams, stubs, contract moves, and old-structure test rewrites in one large-but-shallow PR, reviewed section-by-section against the pinned map. Behavior-preserving where possible (green-because-inert, not green-because-unwired); zero smuggled feature content. Epic-level green applies at this boundary, once.
- **Each system gets one design sitting before its first change.** A system is a set of rules a user of the product meets as one thing. The parent session brings the whole rule set to the user in one sitting, never piecemeal as the system's changes are proposed. Before the sitting it walks the rules through played-out scenarios, on paper, and brings the gaps it found as the sitting's questions. The result is one design document for that system in the arc's folder, `design-<system>.md`, and every change of the system is built from it. A change that finds its system's design wrong goes back to that document, with a dated entry, and to the user only when the question changes what the product does.
- **Fills are interior, and the spine is ownership, not a frozen list.** Every change after the skeleton declares its region. A fill may add to a shared shape its region owns without an amendment. Changing or removing a shape another region reads, or writing to a shape its region does not own, stops the fill; the question goes back to the map.
- **Amendments happen at the map, whole-model.** A fill that discovers the structural model is wrong pauses; the pinned doc gets a dated amendment — what was wrong, the re-derived shape, which already-filled regions it invalidates — then fills resume. Never a local carve-out in the blocked fill's proposal.
- **Drift alarm.** 0–2 amendments per arc is a healthy map; an amendment per slice means there is no map — stop filling and re-map. Only amendments to the structural model count: a system design's dated entries and a fill's additions to shapes its region owns are not map amendments. The weekly report carries the amendment count per active arc.

## Closing an effort

At close, `arc.md`'s `status:` becomes `closed`, the directory moves to `docs/arcs/closed/<close-date>-<name>/`, and — for a mapped arc — the closing step resolves the map's afterlife explicitly: it graduates to `docs/architecture/` as a settled description of the built system, or its durable content folds into an existing `docs/architecture/` doc as a dated amendment. `arc.md` records which disposition was taken.
