# meta-deepen-workflow Specification

## Purpose

Defines the contract for the `openspec-deepen` skill (`/opsx:deepen`): a four-phase workflow (explore → present candidates → grilling → OpenSpec handoff) that turns architectural friction in the codebase into a scaffolded OpenSpec change ready for `/opsx:apply`. Specifies vocabulary-first reads, candidate-presentation discipline (Files / Problem / Solution / Benefits, no interface signatures during Phase 2), the three Phase 3 side-effect points (domain term → `openspec/config.yaml` `context:`; rejected alternative → `design.md` "## Decisions"; whole-candidate rejection → `openspec/architecture/rejected.md`), the parallel Design-It-Twice fan-out procedure, the Phase 4 handoff to `openspec new change` plus the validation-failure protocol, and the grilling-output → artifact-fill mapping. Pure-internal refactors that touch no behavioral surface are routed to `/opsx:propose` instead.

## Requirements

### Requirement: Vocabulary docs are vendored at `openspec/architecture/`

The repository SHALL contain five files at `openspec/architecture/`: `LANGUAGE.md`, `DEEPENING.md`, `INTERFACE-DESIGN.md`, `HTML-REPORT.md`, and `README.md`. The first four SHALL be copies of the matching files at `https://github.com/mattpocock/skills/tree/main/skills/engineering/improve-codebase-architecture` with no edits to methodology text — only the cross-references to non-vendored sister-skill paths (`grill-with-docs/CONTEXT-FORMAT.md`, `grill-with-docs/ADR-FORMAT.md`) MAY be rewritten.

#### Scenario: All five vendored files are present
- **WHEN** the change is archived
- **THEN** `openspec/architecture/LANGUAGE.md`, `DEEPENING.md`, `INTERFACE-DESIGN.md`, `HTML-REPORT.md`, and `README.md` all exist
- **AND** none of the four vocabulary docs contain references to `grill-with-docs/`

### Requirement: Vendored docs README records provenance

The `openspec/architecture/README.md` SHALL document the upstream source URL, the commit SHA the docs were vendored from, and the list of cross-reference rewrites applied. If no cross-reference rewrites were necessary, the README SHALL state this explicitly (e.g., "Cross-reference rewrites: none — all references in vendored docs resolve to co-located files").

#### Scenario: README records provenance
- **WHEN** a reader opens `openspec/architecture/README.md`
- **THEN** the file names the upstream repository (`mattpocock/skills`) and the commit SHA the vendored files came from
- **AND** lists each cross-reference rewrite (upstream path → local replacement), or explicitly states "none" if no rewrites were applied

### Requirement: Deepen skill exists with the conventional shape

A skill SHALL exist at `.claude/skills/openspec-deepen/SKILL.md` carrying the conventional frontmatter field set (`name`, `description`, `license`, `compatibility`, `metadata` with `author` and `version`). A slash-command shim SHALL exist at `.claude/commands/opsx/deepen.md` mirroring the shape of the sibling shims at `.claude/commands/opsx/{propose,apply,archive,explore,sync}.md`.

#### Scenario: Skill discoverable
- **WHEN** Claude Code lists available skills
- **THEN** `openspec-deepen` appears in the list with a description that mentions architectural friction or deepening
- **AND** `/opsx:deepen` appears in the slash command list

#### Scenario: Frontmatter follows convention
- **WHEN** a maintainer reads `.claude/skills/openspec-deepen/SKILL.md` frontmatter
- **THEN** the fields `name`, `description`, `license`, `compatibility`, and `metadata` (with `author` and `version`) are all present

### Requirement: Phase 1 reads vocabulary before exploring

When invoked, the skill SHALL read `openspec/architecture/LANGUAGE.md` and the `context:` field of `openspec/config.yaml` before walking the codebase. The skill SHALL NOT present candidates without first having loaded the architectural vocabulary.

#### Scenario: SKILL.md instructs vocabulary-first reads
- **WHEN** a maintainer reads `.claude/skills/openspec-deepen/SKILL.md` Phase 1
- **THEN** the Phase 1 instructions name `openspec/architecture/LANGUAGE.md` and `openspec/config.yaml` as the first files to read
- **AND** the Phase 1 instructions specify that code-walking uses the vocabulary terms (`module`, `interface`, `depth`, `seam`, `adapter`, `leverage`, `locality`)

### Requirement: Phase 2 presents candidates without proposing interfaces

The skill SHALL present a numbered list of deepening candidates. Each candidate SHALL include four fields: **Files** (paths involved), **Problem** (current friction), **Solution** (plain-English description of the deepening), **Benefits** (stated in terms of locality, leverage, and how tests would improve). The skill SHALL apply the deletion test (per `LANGUAGE.md`) to every candidate before listing it. The skill SHALL NOT propose any module interface during this phase.

#### Scenario: Candidate fields present
- **WHEN** the skill presents candidates
- **THEN** each candidate lists Files, Problem, Solution, Benefits
- **AND** Benefits cite locality and/or leverage and/or test-surface improvement
- **AND** no interface signature, type, or method shape is included for any candidate

### Requirement: Phase 2 waits for the user's pick

The skill SHALL ask the user which candidate to explore before proceeding.

#### Scenario: User picks before grilling
- **WHEN** the skill finishes presenting candidates
- **THEN** the skill prompts the user to pick a candidate
- **AND** does not proceed to grilling until a pick is given

### Requirement: Phase 3 grilling loop applies the documented side-effect points

During the grilling loop, the skill SHALL handle three side-effect points: a new domain term named, an active-change rejected alternative, and a whole-candidate rejection, each as specified in the requirements that follow. The skill SHALL NOT introduce an `openspec/adrs/` folder or any ADR-shaped artifact.

#### Scenario: No ADR artifact introduced
- **WHEN** the skill handles any of the three side-effect points during grilling
- **THEN** no `openspec/adrs/` folder is created
- **AND** no ADR-shaped artifact is written

### Requirement: Phase 3 offers new domain terms for the context field

**New domain term named.** When a deepened module is named after a concept not present in `openspec/config.yaml` `context:`, the skill SHALL offer to add the term to that field.

#### Scenario: New term offered for context field
- **WHEN** during grilling the user agrees to name a deepened module "Order Intake Coordinator" and the term is not in `openspec/config.yaml` `context:`
- **THEN** the skill offers to add the term to the `context:` field
- **AND** the offer is explicit (the user can say no)

### Requirement: Phase 3 captures rejected alternatives in the transcript

**Active-change rejected alternative.** When, during grilling, the user rejects an alternative interface or sub-design with a load-bearing reason, the skill SHALL record that reason verbatim in the conversation transcript (the live scratch buffer) — keyed by the candidate name and the alternative being rejected — and SHALL NOT attempt to write `design.md` at this point because the change folder does not yet exist.

#### Scenario: Rejection captured in the transcript only
- **WHEN** during Phase 3 the user rejects an alternative interface with a load-bearing reason
- **THEN** the skill records the reason verbatim in the conversation transcript, keyed by the candidate name and the rejected alternative
- **AND** the skill does not attempt to write `design.md` during Phase 3

### Requirement: Phase 4 transcribes captured rejections into design.md

When Phase 4 scaffolds the change folder via `openspec new change`, the artifact-fill step SHALL transcribe each rejection captured during Phase 3 grilling verbatim into `design.md` under "## Decisions" → "Rejected alternatives" as a bulleted entry of the form `- <alternative name>: <reason>`. If no rejection was captured during grilling, the "Rejected alternatives" subsection MAY be omitted.

#### Scenario: Captured rejection reaches design.md verbatim
- **WHEN** during Phase 3 the user rejects an alternative interface "Adapter-per-caller" with the reason "duplicates seam logic across three callers"
- **AND** the session proceeds through Phase 4 to a scaffolded change folder
- **THEN** the resulting `openspec/changes/<name>/design.md` contains a "## Decisions" section with a "Rejected alternatives" subsection
- **AND** that subsection contains the entry `- Adapter-per-caller: duplicates seam logic across three callers` exactly as captured
- **AND** no rejection-reason text is lost between Phase 3 capture and Phase 4 write

### Requirement: Phase 3 offers to record whole-candidate rejections

**Whole-candidate rejection.** When the user rejects an entire candidate with a load-bearing reason and no change will be created, the skill SHALL offer to append a note to `openspec/architecture/rejected.md` (lazy-creating the file if needed) so the same candidate is not re-suggested in future sessions.

#### Scenario: Rejected candidate captured
- **WHEN** the user rejects a candidate with a reason that would cause the same candidate to be re-suggested in future sessions
- **THEN** the skill offers to append a note to `openspec/architecture/rejected.md`
- **AND** does not proceed to create an ADR file

### Requirement: Phase 3 may invoke the Design-It-Twice fan-out

When the user requests alternative interface designs, the skill SHALL follow the procedure in `openspec/architecture/INTERFACE-DESIGN.md`: spawn 3 or more sub-agents in parallel via the Claude Code `Agent` tool with `subagent_type: "general-purpose"`. Each sub-agent SHALL receive a different design-constraint prompt drawn from `INTERFACE-DESIGN.md`: minimize-surface, maximize-flexibility, optimize-for-common-caller, ports-and-adapters.

#### Scenario: Fan-out runs in parallel with general-purpose subagents
- **WHEN** the user requests alternative interface designs during grilling
- **THEN** the skill issues 3 or more `Agent` tool calls in a single assistant message
- **AND** every one of those `Agent` calls uses `subagent_type: "general-purpose"`
- **AND** each call's prompt cites a distinct design constraint from `INTERFACE-DESIGN.md` (minimize-surface, maximize-flexibility, optimize-for-common-caller, ports-and-adapters)

### Requirement: Design-It-Twice fan-out does not use Explore or Plan subagents

The `Explore` subagent is reserved for codebase reading and SHALL NOT be used for design fan-out; `Plan` is reserved for plan authoring and SHALL NOT be used either.

#### Scenario: Reserved subagents excluded from the fan-out
- **WHEN** the skill runs the Design-It-Twice fan-out
- **THEN** no `Agent` call in the fan-out uses `subagent_type: "Explore"`
- **AND** no `Agent` call in the fan-out uses `subagent_type: "Plan"`

### Requirement: Design-It-Twice results are compared with an opinionated recommendation

After the Design-It-Twice fan-out, the skill SHALL present the resulting designs sequentially, then compare them by depth, locality, and seam placement, and give an opinionated recommendation.

#### Scenario: Recommendation is opinionated
- **WHEN** the skill presents the comparison after the fan-out
- **THEN** a single recommendation is given (or a hybrid is proposed)
- **AND** the recommendation cites depth, locality, or seam placement as rationale

### Requirement: Phase 4 hands off to the OpenSpec change pipeline

Once the design has crystallized, the skill SHALL: (1) derive a kebab-case change name, (2) run `openspec new change <name>` to scaffold, (3) read artifact build order via `openspec status --change <name> --json`, (4) fill `proposal.md`, `design.md`, `tasks.md`, and any delta specs by mapping grilling output to the documented sections, (5) run `openspec validate <name>` and confirm it exits clean before declaring the session complete.

#### Scenario: Change validates with at least one delta
- **WHEN** Phase 4 completes
- **THEN** `openspec validate <name>` exits clean
- **AND** the change folder contains `proposal.md`, `design.md`, `tasks.md`
- **AND** at least one delta file exists at `openspec/changes/<name>/specs/<capability>/spec.md` containing a non-empty `## MODIFIED Requirements` block (or `## ADDED Requirements` if a genuinely new behavioral surface is introduced)

### Requirement: Phase 4 writes no application code

The skill SHALL NOT write any application code (any file outside `openspec/changes/<name>/`).

#### Scenario: No application code written
- **WHEN** the deepen session ends
- **THEN** no files outside the following set have been modified: `openspec/changes/<name>/`, `openspec/config.yaml` (only if the user accepted a context-field addition during Phase 3), and `openspec/architecture/rejected.md` (only if the user accepted a whole-candidate rejection note during Phase 3)
- **AND** the skill's final message tells the user to run `/opsx:apply` to implement

### Requirement: Phase 4 validation-failure protocol is load-bearing

If `openspec validate <name>` fails in Phase 4, the skill SHALL follow this validation-failure protocol and SHALL NOT declare Phase 4 complete. If `openspec validate <name>` exits non-zero after artifact-fill, the skill SHALL attempt at most one targeted fix-up pass that edits only the specific files named in the validator's error output. If validation still fails after that pass, the skill SHALL apply the persistent-failure requirements that follow.

#### Scenario: One fix-up pass attempted before reporting
- **WHEN** the first `openspec validate <name>` run fails
- **THEN** the skill makes at most one targeted edit pass scoped to the files named in the validator error
- **AND** re-runs `openspec validate <name>` once before invoking the remediation-block path

### Requirement: Persistent validation failure leaves the change folder intact

If validation still fails after the one fix-up pass, the skill SHALL leave the change folder `openspec/changes/<name>/` intact on disk — it SHALL NOT delete or move the partial folder.

#### Scenario: Persistent validation failure leaves a recoverable folder
- **WHEN** `openspec validate <name>` fails twice (initial run and after the one fix-up pass)
- **THEN** `openspec/changes/<name>/proposal.md`, `design.md`, `tasks.md`, and any delta spec files written so far still exist on disk
- **AND** the skill's final message contains the validator command, its raw error output, and a list of each flagged file with the validator's cited section
- **AND** the final message does not say the session is complete and does not recommend `/opsx:apply`

### Requirement: Persistent validation failure prints a remediation block

If validation still fails after the one fix-up pass, the skill SHALL print a remediation block to the user containing: (a) the exact validator command that failed, (b) the verbatim stderr/stdout of the failing validator run, (c) a per-file list of every artifact the validator flagged, with the specific section or line cited by the validator next to each path.

#### Scenario: Remediation block names command, output and flagged files
- **WHEN** validation still fails after the one fix-up pass
- **THEN** the skill prints the exact validator command that failed and the verbatim stderr/stdout of that run
- **AND** lists every flagged artifact path with the section or line the validator cited next to it

### Requirement: Persistent validation failure is reported as incomplete

If validation still fails after the one fix-up pass, the skill SHALL explicitly state that Phase 4 is NOT complete and that `/opsx:apply` SHALL NOT be run against this change until the user has manually edited the listed files and re-run `openspec validate <name>` to a clean exit. The skill SHALL NOT print a "session complete" or "ready to apply" message on this path.

#### Scenario: Incomplete state stated, no completion message
- **WHEN** validation still fails after the one fix-up pass
- **THEN** the skill states that Phase 4 is NOT complete and that `/opsx:apply` must not be run until the listed files are fixed and `openspec validate <name>` exits clean
- **AND** the skill prints no "session complete" or "ready to apply" message

### Requirement: Artifact-fill mapping from grilling output

When filling artifacts in Phase 4, the skill SHALL use the mapping from grilling output to artifact sections given in the "Artifact sections filled from the mapping" scenario below.

#### Scenario: Artifact sections filled from the mapping
- **WHEN** the skill fills artifacts in Phase 4
- **THEN** each artifact section is filled from its grilling source as follows:

| Artifact section | Source from grilling |
|---|---|
| `proposal.md` `## Why` | Selected candidate's Problem + the deletion-test result |
| `proposal.md` `## What Changes` | Selected candidate's Solution, summarized as the deepening |
| `proposal.md` `## Capabilities` | Existing capability spec(s) corresponding to the deepened module, listed under Modified Capabilities. New capability listed only if the deepening introduces a genuinely new behavioral surface. |
| `proposal.md` `## Impact` | Locality / leverage / test-surface gains |
| `design.md` `## Context` | Friction analysis + dependency category from `DEEPENING.md` + what sits behind the seam |
| `design.md` `## Decisions` | Chosen interface, with Design-It-Twice alternatives if the fan-out was run; plus a "Rejected alternatives" subsection populated verbatim from any rejection reasons captured in the Phase 3 transcript |
| `design.md` `## Risks / Trade-offs` | Seam-discipline notes, internal-vs-external seam choices, test-replacement strategy |
| `tasks.md` | Refactor steps, plus an explicit "delete obsolete unit tests on shallow modules" step and a "write new tests at the deepened interface" step (per `DEEPENING.md` "replace, don't layer") |
| `specs/<capability>/spec.md` (delta) | The skill SHALL emit at least one delta file. For a typical deepening, this is a `## MODIFIED Requirements` block on the existing capability whose scenarios are rewritten to reflect the deepened interface (replace-don't-layer: scenarios describing the old shallow surface SHALL be replaced, not appended to). If the candidate introduces a genuinely new behavioral surface, a `## ADDED Requirements` block is used instead. |

#### Scenario: Test-replacement steps present in tasks
- **WHEN** the skill writes `tasks.md` for a deepening change
- **THEN** at least one task step deletes obsolete unit tests on shallow modules
- **AND** at least one task step writes new tests at the deepened module's interface

#### Scenario: Design-It-Twice alternatives appear in Decisions
- **WHEN** the user ran the Design-It-Twice fan-out before crystallizing
- **THEN** the alternatives are recorded under `design.md` "## Decisions"
- **AND** the chosen interface is named explicitly with rationale citing depth, locality, or seam placement

### Requirement: Phase 4 emits at least one delta spec that replaces old scenarios

When filling artifacts in Phase 4, the skill SHALL emit at least one delta file at `specs/<capability>/spec.md`. In a `## MODIFIED Requirements` block, scenarios describing the old shallow surface SHALL be replaced, not appended to (replace-don't-layer).

#### Scenario: Delta replaces the shallow-surface scenarios
- **WHEN** the skill writes a `## MODIFIED Requirements` delta for a typical deepening
- **THEN** at least one delta file exists under `specs/<capability>/spec.md`
- **AND** scenarios describing the old shallow surface are replaced, not appended to

### Requirement: Pure-internal refactors are not eligible for the deepen skill

If during Phase 3 the user and skill conclude that the deepening touches no behavioral surface — i.e., no scenario in any existing capability spec would be rewritten and no new behavioral surface is introduced — the deepening is NOT eligible for the `openspec-deepen` pipeline. The skill SHALL stop before Phase 4 and SHALL NOT run `openspec new change`.

#### Scenario: No behavioral surface routes to openspec-propose
- **WHEN** at the end of Phase 3 the skill determines no scenario in any existing capability spec needs rewriting and no new behavioral surface is introduced
- **THEN** the skill does not invoke `openspec new change`
- **AND** the skill's final message tells the user to use `/opsx:propose` instead, or to handle the work as an untracked refactor
- **AND** no folder is created under `openspec/changes/`

### Requirement: Pure-internal refactors are routed to `/opsx:propose`

When a deepening is found to be a pure-internal refactor that touches no behavioral surface, the skill SHALL tell the user that pure-internal refactors should be routed through `/opsx:propose` (or handled as an untracked refactor outside the OpenSpec change pipeline).

#### Scenario: Routing message names the alternatives
- **WHEN** the skill stops before Phase 4 because the deepening touches no behavioral surface
- **THEN** the skill tells the user to route the work through `/opsx:propose`
- **AND** names handling it as an untracked refactor outside the OpenSpec change pipeline as the alternative
