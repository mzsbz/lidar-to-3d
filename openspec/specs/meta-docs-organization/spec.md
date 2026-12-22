# meta-docs-organization Specification

## Purpose

Codifies the docs taxonomy and effort-lifecycle contract: what lives in `docs/arcs/` (directory-per-effort, lifecycle as location, `arc.md` status vocabulary), what `docs/HANDOFF.md` owns as the slim cross-cutting index (with `docs/CLOSED.md` beside it as the record of closed arcs and dropped topics), what qualifies for `docs/architecture/` (durable normative) vs `docs/reports/` (immutable reference / generated output), and the graduation rule when an arc closes. It exists because the obvious alternative — one growing handoff file carrying per-thread working state, with amendable normative maps filed alongside inert reference material — puts an effort's record in three places at once and makes parallel work collide on a shared file.

## Requirements

### Requirement: Directory-per-effort arc records with lifecycle as location
Every multi-change effort (arc, exploration, or parked thread) SHALL be recorded as exactly one directory under `docs/arcs/`: `docs/arcs/open/<name>/` while the effort is live and `docs/arcs/closed/<close-date>-<name>/` after it closes, where `<close-date>` is `YYYY-MM-DD`.

#### Scenario: Effort opens
- **WHEN** a new effort is opened (an explore session produces a thread worth tracking)
- **THEN** a directory `docs/arcs/open/<name>/` is created containing at minimum `arc.md`, and `docs/HANDOFF.md` gains a one-line link to it

#### Scenario: Effort closes
- **WHEN** an effort closes (completed, abandoned, or absorbed)
- **THEN** its directory moves to `docs/arcs/closed/<close-date>-<name>/` with `arc.md` updated to `status: closed`, and its `docs/HANDOFF.md` line is removed from the open list

### Requirement: Arc directory holds the effort's whole working record
The arc directory SHALL contain an `arc.md` status file, and — when the corresponding artifacts exist — the effort's pinned map as `map.md`, one design document per system as `design-<system>.md`, and its pre-map exploration document(s). An effort's working record SHALL NOT be split across trees: its status, map, designs, and explorations live in its arc directory, not in `docs/HANDOFF.md` prose or `docs/reports/`.

#### Scenario: Effort has a map and explorations
- **WHEN** an effort has a pinned map and pre-map exploration document(s)
- **THEN** its arc directory holds `arc.md`, `map.md`, and the exploration document(s), and none of its status, map, or explorations lives in `docs/HANDOFF.md` prose or under `docs/reports/`

### Requirement: arc.md carries machine-readable status
Each arc directory's `arc.md` SHALL open with a fixed header block, and that block SHALL be mechanically parseable rather than merely conventional. The block runs from the file's first line to its first blank line, and every line in it SHALL be a `key: value` pair — no title, heading, or prose may precede it.

#### Scenario: Header block contains a line that is not a key-value pair
- **WHEN** a line between an `arc.md`'s first line and its first blank line is not a `key: value` pair
- **THEN** `scripts/check-arc-status.mjs` reports that line as a violation

### Requirement: arc.md header keys are unique
No key SHALL appear more than once in an `arc.md` header block: a repeated key leaves that field with no single value, which is the same unparseable state as prose inside the block.

#### Scenario: Header repeats a key
- **WHEN** an `arc.md` header block carries the same key twice — a second `status:` line, say, whose value is narrative prose rather than a vocabulary token
- **THEN** `scripts/check-arc-status.mjs` reports the repeat as a violation, naming the line of the second occurrence, because a repeated key leaves the field with no single value

### Requirement: arc.md status line is a bare vocabulary token
The `arc.md` header block's first line SHALL be `status:` followed by exactly one bare vocabulary token from `exploring | mapped | filling | parked | closed`, with no bold, no capitalization change, no parenthetical qualifier, and no trailing prose.

#### Scenario: Malformed header is a hygiene finding
- **WHEN** a hygiene sweep encounters an `arc.md` whose header lacks a parseable `status:` field or carries a value outside the vocabulary
- **THEN** the sweep records it as a finding

### Requirement: arc.md opened date is a real ISO date
The `arc.md` header block SHALL additionally carry `opened:` as a real ISO `YYYY-MM-DD` calendar date — a well-shaped but non-existent date such as `2026-02-30` or `2026-13-01` does not satisfy this.

#### Scenario: Header date is well-shaped but not a real date
- **WHEN** an `arc.md` header carries an `opened:` or `closed:` value matching `YYYY-MM-DD` that names no real calendar day, such as `2026-02-30` or `2026-13-01`
- **THEN** `scripts/check-arc-status.mjs` reports it as a violation, while a real leap day such as `2028-02-29` passes

### Requirement: arc.md status agrees with its directory
Status and directory SHALL agree in **both** directions: an `arc.md` under `docs/arcs/closed/` SHALL carry `status: closed` and a real ISO-dated `closed:` field, and an `arc.md` under `docs/arcs/open/` SHALL NOT carry `status: closed`, because a closed effort's directory moves to `docs/arcs/closed/<close-date>-<name>/`.

#### Scenario: Closed arc directory disagrees with its status field
- **WHEN** an `arc.md` under `docs/arcs/closed/` carries a `status:` other than `closed`, or omits an ISO-dated `closed:` field
- **THEN** `scripts/check-arc-status.mjs` reports it as a violation

#### Scenario: Open arc directory claims a closed status
- **WHEN** an `arc.md` under `docs/arcs/open/` carries `status: closed`
- **THEN** `scripts/check-arc-status.mjs` reports it as a violation, because a closed effort's directory moves to `docs/arcs/closed/<close-date>-<name>/`

### Requirement: arc.md amendments field is an integer
An `amendments:` field in an `arc.md` header block, when present, SHALL be an integer.

#### Scenario: Amendments value is not an integer
- **WHEN** an `arc.md` header block carries an `amendments:` field whose value is not an integer
- **THEN** `scripts/check-arc-status.mjs` reports it as a violation

### Requirement: arc.md header fields are a minimum, not a closed set
The `arc.md` header block's mandated fields SHALL be treated as a minimum, not a closed set: keys beyond them are permitted, so an arc may record additional single-line facts (for example `disposition:`) in its header without violating the header requirements.

#### Scenario: Header carries a field beyond the mandated set
- **WHEN** an `arc.md` header block includes a single-line `key: value` pair the field list does not name, such as `disposition: graduated`
- **THEN** the check passes, because the mandated fields are a minimum rather than a closed set

### Requirement: arc.md narrative lives below the header block
Content that does not fit a bare `key: value` line — close narrative, disposition rationale, build history, amendment accounting — SHALL live in the `arc.md` file's body below the header block, never inside a header field's value.

#### Scenario: Arc records its close narrative
- **WHEN** an arc's close narrative, disposition rationale, build history, or amendment accounting is written into its `arc.md`
- **THEN** it is placed in the file body below the header block, not inside any header field's value

### Requirement: arc.md header rules are enforced by the rail check
The `arc.md` header requirements in this spec SHALL be enforced mechanically by the rail check `scripts/check-arc-status.mjs`, which validates every `docs/arcs/open/*/arc.md` and `docs/arcs/closed/*/arc.md` and exits non-zero with a `file:line` diagnostic per offender.

#### Scenario: Malformed header fails the rails check
- **WHEN** a pull request adds or edits an `arc.md` whose first line is not `status:` followed by a bare vocabulary token — because a title precedes it, the value is bolded or capitalized, or narrative prose follows the token on the same line
- **THEN** `scripts/check-arc-status.mjs` exits non-zero naming that `file:line`, and the rails workflow fails on the pull request that introduced it

### Requirement: Cadence reporting derives effort counts from arc headers
Cadence reporting SHALL derive its open/parked effort counts and per-arc amendment counts from the `arc.md` header fields and from the directory listing of `docs/arcs/open/`, never by parsing prose sections; the rail check is what makes that derivation sound rather than best-effort.

#### Scenario: Cadence report counts efforts
- **WHEN** the cadence report computes the open-threads metric
- **THEN** it counts directories under `docs/arcs/open/`, splitting active from parked by each `arc.md`'s `status:` field, and reads each mapped arc's `amendments:` field for the doctrine's per-arc amendment count

### Requirement: HANDOFF.md is the slim cross-cutting index
`docs/HANDOFF.md` SHALL remain the single work-in-flight entrypoint under its existing name and SHALL contain only live cross-cutting content: a current-posture paragraph, the "next up" cross-arc sequencing queue, one line per open arc linking `docs/arcs/open/<name>/arc.md`, and the directory-conventions table. Per-arc working state (checklists, fill status, amendment logs) SHALL NOT appear in `docs/HANDOFF.md`; it lives in the arc's own `arc.md`.

#### Scenario: Slice lands within an arc
- **WHEN** a change lands that advances an open arc without changing cross-arc sequencing
- **THEN** the arc's `arc.md` is updated and `docs/HANDOFF.md` is not touched

### Requirement: Closed-thread narrative lives in CLOSED.md
Closed-thread narrative SHALL NOT accumulate in `docs/HANDOFF.md`. A finished change is recorded by its entry in `openspec/changes/archive/` and SHALL NOT be listed anywhere else, because open changes that write to one shared list conflict. The sibling ledger `docs/CLOSED.md` SHALL record what has no archive entry of its own, closed arcs and dropped topics, as newest-first dated bullets. It is not loaded by default and carries no size budget.

#### Scenario: Change closes and is archived
- **WHEN** an individual change is archived and its close neither changes cross-arc sequencing nor opens or closes an effort
- **THEN** neither `docs/CLOSED.md` nor `docs/HANDOFF.md` is touched

#### Scenario: Arc closes
- **WHEN** an arc closes
- **THEN** `docs/CLOSED.md` gains a dated bullet at the top linking its `docs/arcs/closed/` directory

### Requirement: HANDOFF.md writes are limited to sequencing and effort events
Writes to `docs/HANDOFF.md` SHALL be limited to cross-arc sequencing changes and **effort** open/close events. A *change* close is not an *effort* close: when an individual change lands and is archived, `docs/HANDOFF.md` is touched only if that close also changes cross-arc sequencing or opens or closes an effort.

#### Scenario: Sequencing changes
- **WHEN** the next-up ordering across arcs changes, or an arc opens or closes
- **THEN** `docs/HANDOFF.md` is updated in that commit

### Requirement: Dated decision citations stay in HANDOFF.md
Dated decision citations (for example `user-ratified YYYY-MM-DD`) attached to a still-live queue item SHALL be retained verbatim in `docs/HANDOFF.md`, because they are the standing authority for the current ordering rather than history.

#### Scenario: Live queue item carries a dated citation
- **WHEN** `docs/HANDOFF.md` is edited while a still-live queue item carries a dated decision citation such as `user-ratified YYYY-MM-DD`
- **THEN** the citation is retained verbatim in `docs/HANDOFF.md` rather than moved to `docs/CLOSED.md`

### Requirement: Arc-scoped maps live in the arc and graduate at close
While an arc is open, its pinned map (per the map-then-fill doctrine) SHALL live at `docs/arcs/open/<name>/map.md` and receive its dated amendments there. When the arc closes, the closing step SHALL resolve the map's afterlife explicitly: either the map graduates (moves) to `docs/architecture/` as a settled description of the built system, or its durable content is folded into an existing `docs/architecture/` doc as a dated amendment.

#### Scenario: Fill amends the map
- **WHEN** a fill discovers the map is wrong and lands a dated amendment per the map-then-fill doctrine
- **THEN** the amendment is written into `docs/arcs/open/<name>/map.md` and the arc's `amendments:` count is incremented

#### Scenario: Arc closes with a ratified map
- **WHEN** an arc with a `map.md` closes
- **THEN** the map moves to `docs/architecture/` (or amends an existing doc there), the arc directory retains a pointer to the destination, and `arc.md` records the disposition

### Requirement: Arc records its map disposition
When an arc with a map closes, the arc's `arc.md` SHALL record which map disposition was taken — graduation to `docs/architecture/` or a dated amendment folded into an existing `docs/architecture/` doc.

#### Scenario: Closed arc names its map disposition
- **WHEN** an arc whose map's afterlife was resolved at close is moved to `docs/arcs/closed/<close-date>-<name>/`
- **THEN** its `arc.md` states whether the map graduated to `docs/architecture/` or was folded into an existing `docs/architecture/` doc as a dated amendment

### Requirement: Map relocation is not an amendment
A non-semantic relocation of a map is not a doctrine amendment and SHALL NOT increment the amendment count.

#### Scenario: Map moves without semantic change
- **WHEN** a `map.md` is relocated without any change to what it says
- **THEN** the arc's `amendments:` count is not incremented

### Requirement: docs taxonomy — architecture is normative, reports are inert
`docs/architecture/` SHALL hold only durable normative documents with no arc lifetime (system models, doctrines, conventions, lessons). `docs/reports/` SHALL hold only inert material: one-off immutable reference reports and generated cadence output under `docs/reports/weekly/` (per its README). No document under `docs/reports/` may be normative or serve as an open effort's working record.

#### Scenario: New normative doc is produced outside an arc
- **WHEN** a settled, durably-true system description or doctrine document is written
- **THEN** it is placed under `docs/architecture/`, not `docs/reports/`

#### Scenario: A reports doc turns out to need amendment
- **WHEN** a document under `docs/reports/` needs substantive ongoing amendment to stay true
- **THEN** it is reclassified — moved to `docs/architecture/` or into an open arc — rather than amended in place

### Requirement: Open work is tracked only in HANDOFF.md and open arcs
No open work SHALL be tracked anywhere except `docs/HANDOFF.md` plus `docs/arcs/open/` (with `openspec/deferred/` retaining its existing issue-backed tracking for parked scopes).

#### Scenario: Open work is recorded
- **WHEN** a piece of open work is tracked
- **THEN** it is tracked in `docs/HANDOFF.md` or under `docs/arcs/open/`, unless it is a parked scope tracked by `openspec/deferred/`'s existing issue-backed tracking
