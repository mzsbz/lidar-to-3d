# meta-spec-format Specification

## Purpose

Defines the structural shape that main capability specs at `openspec/specs/<capability>/spec.md` SHALL take — a `## Purpose` section (authorial prose, non-`TBD`) followed by exactly one `## Requirements` section, with no delta-style headers (`## ADDED/MODIFIED/REMOVED/RENAMED Requirements`) anywhere in the file. Codifies what `openspec validate <capability> --strict` already enforces, plus adjacent conventions (non-`TBD` Purpose, single Requirements heading, prefixed capability names, archive-promotion contract) so the rules are reviewable capabilities rather than tribal ones.

## Requirements

### Requirement: Main spec frame structure
Each main capability spec at `openspec/specs/<capability>/spec.md` SHALL begin with a `## Purpose` section followed by a `## Requirements` section. No other top-level (`##`) headers SHALL appear between, before, or after them. Requirements live exclusively under the single `## Requirements` heading.

#### Scenario: Strict-clean spec passes
- **WHEN** a spec begins with `## Purpose\n[paragraph]\n\n## Requirements\n### Requirement: ...`
- **THEN** `openspec validate <capability> --strict` reports the spec as passing
- **AND** this spec file itself is an example in the current repository

#### Scenario: Spec missing Purpose fails
- **WHEN** a spec begins with `## Requirements` (or any delta header) without a preceding `## Purpose` section
- **THEN** `openspec validate <capability> --strict` reports the spec as failing
- **AND** the failure message identifies the missing Purpose section

#### Scenario: Delta header in main spec fails
- **WHEN** a main spec uses `## ADDED Requirements` as its top-level requirements header
- **THEN** `openspec validate <capability> --strict` reports the spec as failing
- **AND** the failure is recorded as a malformed-header issue

#### Scenario: Change delta keeps the delta header set
- **WHEN** a change delta under `openspec/changes/<change>/specs/<capability>/spec.md` uses the delta header set (`## ADDED/MODIFIED/REMOVED/RENAMED Requirements`)
- **THEN** this rule does not apply — it applies to **main** specs only, and change deltas use the delta header set instead

### Requirement: Purpose section content
The `## Purpose` section SHALL contain at least one non-empty paragraph (one to several sentences) that summarizes what the capability defines and why it exists. It SHALL NOT consist solely of placeholder text such as `TBD`, `tbd`, `TODO`, or `Update Purpose after archive`.

#### Scenario: Real Purpose paragraph passes review
- **WHEN** a spec's `## Purpose` reads "Defines what the repo's CI workflow set guarantees: the repo-convention rail scripts run unconditionally on every push and pull request, the heavy build/test job is path-filtered away from documentation paths, and the two together guarantee every pull request carries at least one check."
- **THEN** the Purpose is considered conforming
- **AND** `node scripts/check-spec-purpose.mjs` does not report that file

#### Scenario: TBD placeholder fails the gate
- **WHEN** a spec's `## Purpose` reads "TBD - created by archiving change <name>. Update Purpose after archive."
- **THEN** the Purpose is non-conforming and SHALL be replaced before the spec is treated as production-ready
- **AND** `node scripts/check-spec-purpose.mjs` exits 1 and names that file with the line number of the offending Purpose body

### Requirement: Purpose section holds no requirement content
The `## Purpose` section is an authorial summary, not a list of requirements. It SHALL NOT contain `### Requirement:` blocks, `#### Scenario:` blocks, or delta-style markers.

#### Scenario: Requirement blocks under Purpose rejected
- **WHEN** a spec's `## Purpose` section contains a `### Requirement:` heading
- **THEN** the spec is considered non-conforming; the requirement SHALL be moved under `## Requirements`

### Requirement: Purpose placeholder check
The placeholder prohibition SHALL be mechanically checkable: `node scripts/check-spec-purpose.mjs` reads every `openspec/specs/<capability>/spec.md`, exits 0 when no Purpose section is empty or placeholder-only, and exits 1 listing `file:line` for each offender.

#### Scenario: Empty Purpose fails the gate
- **WHEN** a spec has a `## Purpose` heading followed immediately by `## Requirements` with no prose between them
- **THEN** `node scripts/check-spec-purpose.mjs` exits 1 and names that file

#### Scenario: Placeholder quoted inside a scenario is not an offender
- **WHEN** a spec contains the string `TBD - created by archiving change` inside a `#### Scenario:` block that documents this prohibition, while its own `## Purpose` section carries real prose
- **THEN** the spec conforms and `node scripts/check-spec-purpose.mjs` does not report it
- **AND** the check therefore SHALL test the content of the `## Purpose` section, not the presence of the string anywhere in the file

### Requirement: Purpose placeholder check scope
Delta specs under `openspec/changes/**` (including `openspec/changes/archive/**`) SHALL be out of the placeholder check's scope — they carry delta headers, and a Purpose section only when they create a capability. The check SHALL decide placeholder-ness only; whether a non-placeholder Purpose is *well written* remains a code-review property.

#### Scenario: Delta spec is not checked
- **WHEN** a delta spec under `openspec/changes/archive/**` carries `## ADDED Requirements` and no `## Purpose` section
- **THEN** `node scripts/check-spec-purpose.mjs` does not report that file

### Requirement: Single Requirements section
Each main capability spec SHALL have exactly one `## Requirements` section. Multiple `## Requirements` headers, or a mix of `## Requirements` plus `## ADDED Requirements` (or any other delta header), is non-conforming. When prior changes have left two requirement blocks in the same file, they SHALL be merged into one under the single `## Requirements` heading at the top of the spec, preserving requirement order and text.

#### Scenario: Two requirement blocks must be merged
- **WHEN** a spec contains a `## Requirements` section followed later by another `## ADDED Requirements` section
- **THEN** the spec is non-conforming; both blocks SHALL be merged under the single top `## Requirements` heading with all requirements and scenarios preserved verbatim

#### Scenario: One Requirements section passes
- **WHEN** a spec contains exactly one `## Requirements` heading and all `### Requirement:` blocks live under it
- **THEN** the spec conforms to this requirement

### Requirement: Archive promotion preserves the frame
When a change archives, the archive workflow promotes its delta files (under the change's `specs/<capability>/spec.md`) into main specs (under `openspec/specs/<capability>/spec.md`). The promoted spec SHALL conform to the rules above: `## Purpose` present and non-placeholder, single `## Requirements` heading, no delta-style headers in the resulting main spec.

#### Scenario: Promoted spec conforms to the frame
- **WHEN** a change with `specs/foo/spec.md` archives
- **THEN** the resulting `openspec/specs/foo/spec.md` has a non-placeholder `## Purpose`, a single `## Requirements` heading, and no delta-style headers

### Requirement: Archive promotion rewrites the delta header
If the source delta uses `## ADDED Requirements` (as it must, by the change-spec rules), the archive workflow SHALL produce a main spec where that header has been rewritten to `## Requirements`.

#### Scenario: Promoted spec has rewritten header
- **WHEN** a change with `specs/foo/spec.md` containing `## ADDED Requirements` archives
- **THEN** the resulting `openspec/specs/foo/spec.md` contains `## Requirements` (not `## ADDED Requirements`)

### Requirement: Archive promotion writes a real Purpose
If the target main spec did not previously exist, the archive workflow SHALL ensure a real `## Purpose` section is present in the promoted spec, authored from the change's design or proposal. The archive that creates the capability SHALL write the Purpose before its archive commit, and `node scripts/check-spec-purpose.mjs` SHALL pass at that commit.

#### Scenario: Promoted spec has a real Purpose at its archive commit
- **WHEN** a change archives that creates a new main spec for capability `foo` for the first time
- **THEN** `openspec/specs/foo/spec.md` contains a `## Purpose` section with authored prose, not a placeholder
- **AND** `node scripts/check-spec-purpose.mjs` exits 0 at that archive commit

### Requirement: Placeholder Purpose is never carried transitionally
A placeholder Purpose in a main spec is NOT acceptable transitionally. Deferring the fill until "the next change archives against the same capability" is NOT permitted — such an allowance is unenforceable and accumulates unfilled Purposes across the spec set. The archive tooling itself is out of scope for this capability, which only specifies what conforming output looks like; where the tooling emits a placeholder, the archiving change SHALL replace it before committing.

#### Scenario: Placeholder Purpose blocks the archive
- **WHEN** an archiving change would promote a spec whose `## Purpose` is the scaffolder placeholder
- **THEN** the archive is non-conforming until the Purpose is authored
- **AND** the placeholder SHALL NOT be carried into `openspec/specs/` on the grounds that a later change will fill it

### Requirement: Capability names start with a prefix
Each capability directory at `openspec/specs/<capability>/` SHALL be named `<prefix>-<specific>`, where the prefix is the area it belongs to, such as `meta-`, `infra-` or `release-`. A new area gets a new prefix; no list of them is kept.

#### Scenario: Prefixed name conforms
- **WHEN** a capability is named `infra-ci-workflows` or `meta-spec-format`
- **THEN** the name conforms
