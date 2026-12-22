---
name: openspec-deepen
description: Find architectural friction in the codebase and turn it into a scaffolded OpenSpec change. Use when a module feels shallow, the test-surface is awkward, or related modules feel tangled, and you want to deepen them through Pocock-vocabulary grilling and land the result as a tracked change ready for /opsx:apply.
license: MIT
compatibility: Requires openspec CLI; expects openspec/architecture/{LANGUAGE,DEEPENING,INTERFACE-DESIGN,HTML-REPORT}.md to exist.
metadata:
  author: opsx-rails
  version: "1.2"
---

> **Recommended tier: Opus-class or above.** This is judgment-heavy work; a lower-tier session should say so and stop rather than improvise.

Surface architectural **friction** and propose **deepening opportunities** — refactors that turn shallow modules into deep ones — then scaffold the result as an OpenSpec change. The aim is testability and AI-navigability, landed through the same lifecycle as every other change.

This skill ends by calling `openspec new change` and filling artifacts. It exits before any application code is written; from there `/opsx:apply` takes over.

## Glossary

Use these terms exactly in every suggestion. Consistent language is the point — don't drift into "component," "service," "API," or "boundary." Full definitions in [`openspec/architecture/LANGUAGE.md`](../../../openspec/architecture/LANGUAGE.md).

- **Module** — anything with an interface and an implementation (function, class, package, slice).
- **Interface** — everything a caller must know to use the module: types, invariants, error modes, ordering, config. Not just the type signature.
- **Implementation** — the code inside.
- **Depth** — leverage at the interface: a lot of behaviour behind a small interface. **Deep** = high leverage. **Shallow** = interface nearly as complex as the implementation.
- **Seam** — where an interface lives; a place behaviour can be altered without editing in place. (Use this, not "boundary.")
- **Adapter** — a concrete thing satisfying an interface at a seam.
- **Leverage** — what callers get from depth.
- **Locality** — what maintainers get from depth: change, bugs, knowledge concentrated in one place.

Key principles (see `LANGUAGE.md` for the full list):

- **Deletion test** — imagine deleting the module. If complexity vanishes, it was a pass-through. If complexity reappears across N callers, it was earning its keep.
- **The interface is the test surface.**
- **One adapter = hypothetical seam. Two adapters = real seam.**

This skill is *informed* by the project's domain language (the `context:` field of `openspec/config.yaml`) and by prior load-bearing rejections (`openspec/architecture/rejected.md`, if present). The domain language gives names to good seams; rejected-decision notes record what the skill should not re-suggest.

---

## Phase 1 — Explore

**Read first, in this order:**

1. `openspec/architecture/LANGUAGE.md` — the architectural vocabulary (mandatory).
2. The `context:` field of `openspec/config.yaml` — the project's domain glossary.
3. `openspec/architecture/rejected.md` if it exists — prior load-bearing candidate rejections to avoid re-suggesting.

Do **not** present any candidate before these reads complete. Subsequent code-walking uses the vocabulary terms (`module`, `interface`, `depth`, `seam`, `adapter`, `leverage`, `locality`) — not "component," "service," or "boundary."

**Then walk the codebase** using the `Agent` tool with `subagent_type=Explore` and `model: opus`. Not `scout`: it locates things and does not judge them. Don't follow rigid heuristics — explore organically and note where you experience friction:

- Where does understanding one concept require bouncing between many small modules?
- Where are modules **shallow** — interface nearly as complex as the implementation?
- Where have pure functions been extracted just for testability, but the real bugs hide in how they're called (no **locality**)?
- Where do tightly-coupled modules leak across their seams?
- Which parts of the codebase are untested, or hard to test through their current interface?

Apply the **deletion test** to anything you suspect is shallow: would deleting it concentrate complexity, or just move it? A "yes, concentrates" is the signal you want.

---

## Phase 2 — Present candidates as an HTML report

Write a self-contained HTML file to the OS temp directory so nothing lands in the repo. Resolve the temp dir from `$TMPDIR`, falling back to `/tmp`, and write to `<tmpdir>/architecture-review-<timestamp>.html` so each run gets a fresh file. Open it for the user — `start <path>` on Windows, `open <path>` on macOS, `xdg-open <path>` on Linux — and tell them the absolute path.

The report uses **Tailwind via CDN** for layout and **Mermaid via CDN** for graph-shaped diagrams (call graphs, dependencies, sequences); mix Mermaid with hand-built CSS/SVG for editorial visuals (mass diagrams, cross-sections). Each candidate gets a **before/after visualisation**. Be visual. See [`HTML-REPORT.md`](../../../openspec/architecture/HTML-REPORT.md) for the full scaffold, diagram patterns, and styling/tone guidance.

For **each** candidate, render a card with these fields:

- **Files** — paths/modules involved.
- **Problem** — current friction, in the vocabulary above.
- **Solution** — plain-English description of the deepening (no interface signatures).
- **Benefits** — stated in terms of **locality**, **leverage**, and how tests would improve.
- **Before / After diagram** — side-by-side, illustrating the shallowness and the deepening.
- **Recommendation strength** — one of `Strong`, `Worth exploring`, `Speculative`, rendered as a badge.

Apply the **deletion test** to every candidate before including it. A candidate that doesn't pass the deletion test is not eligible.

Use the project's domain vocabulary (from `openspec/config.yaml` `context:`) for the domain, and `LANGUAGE.md` vocabulary for the architecture. If the domain glossary defines "Encounter," talk about "the Encounter intake module" — not "the FooBarHandler," and not "the Encounter service."

**Previously rejected candidates**: if a candidate revisits something recorded in `openspec/architecture/rejected.md`, surface it only when the friction now warrants reopening, and mark it in the card (a warning callout: _"previously rejected — but worth reopening because…"_). This skill creates no ADRs; `rejected.md` is the local equivalent of the upstream ADR-conflict callout.

**Do NOT propose any module interface during this phase.** No type signatures, no method shapes, no parameter lists. The Solution is plain English only.

End the report with a **Top recommendation** section: which candidate you'd tackle first and why. After the HTML file is written and opened, ask the user: *"Which of these would you like to explore?"* Wait for the user's pick before proceeding.

---

## Phase 3 — Grilling loop

Once the user picks a candidate, drop into a grilling conversation. Walk the design tree with them — constraints, dependencies (classify against `DEEPENING.md` § Dependency categories), the shape of the deepened module, what sits behind the seam, what tests survive.

### Three side-effect points

These happen inline as decisions crystallize:

**1. New domain term named.** When a deepened module is named after a concept not present in the `context:` field of `openspec/config.yaml`, **offer** to add the term to that field. The offer is explicit (the user can say no).

**2. Active-change rejected alternative.** When the user rejects an alternative interface or sub-design with a load-bearing reason, record that reason **verbatim in the conversation transcript** — keyed by the candidate name and the alternative being rejected. Do **not** attempt to write `design.md` here; the change folder doesn't exist yet. In Phase 4, transcribe each captured rejection verbatim into `design.md` "## Decisions" → "Rejected alternatives" as a bulleted entry of the form `- <alternative name>: <reason>`. If no rejection is captured, the subsection MAY be omitted.

**3. Whole-candidate rejection.** When the user rejects the entire candidate with a load-bearing reason and no change will be created, **offer** to append a note to `openspec/architecture/rejected.md` (lazy-create the file if it doesn't exist) so the same candidate isn't re-suggested in future deepen sessions. Skip ephemeral reasons ("not worth it right now") and self-evident ones — only offer when the reason would actually be needed by a future explorer.

**Forbidden:** under no circumstance create an `openspec/adrs/` folder or any ADR-shaped artifact. The three side-effect points above are the *only* persistence mechanisms.

### Design-It-Twice fan-out (optional)

If the user wants to explore alternative interface designs for the deepened module, follow the procedure in [`openspec/architecture/INTERFACE-DESIGN.md`](../../../openspec/architecture/INTERFACE-DESIGN.md):

1. Frame the problem space user-facing (constraints, dependency category, illustrative sketch).
2. **Spawn 3 or more sub-agents in parallel via the `Agent` tool, in a single assistant message,** each with `subagent_type: "general-purpose"`. The `Explore` subagent is for codebase reading and **SHALL NOT** be used here. The `Plan` subagent is for plan authoring and **SHALL NOT** be used here either.
3. Give each sub-agent a different design constraint drawn from `INTERFACE-DESIGN.md`:
   - **minimize-surface** — 1–3 entry points max, maximum leverage per entry.
   - **maximize-flexibility** — many use cases and extension.
   - **optimize-for-common-caller** — make the default case trivial.
   - **ports-and-adapters** — design around ports & adapters for cross-seam dependencies (when applicable).
4. Present the resulting designs sequentially, then compare them by **depth**, **locality**, and **seam placement** in prose.
5. Give your own opinionated recommendation — a single design (or a hybrid). Cite depth, locality, or seam placement as rationale.

### Pure-internal refactor route (no behavioral surface touched)

If by the end of grilling you and the user conclude the deepening touches **no** behavioral surface — i.e., no scenario in any existing capability spec under `openspec/specs/` would be rewritten and no new behavioral surface is introduced — the deepening is **not eligible** for this skill's pipeline. **Stop before Phase 4.** Do not call `openspec new change`. Tell the user:

> "This deepening doesn't change observable behavior, so it shouldn't go through `/opsx:deepen`. Use `/opsx:propose` for a refactor change, or handle it as an untracked refactor outside the OpenSpec change pipeline."

Do not create any folder under `openspec/changes/`.

---

## Phase 4 — Hand off to the OpenSpec change pipeline

When the design has crystallized and a behavioral surface IS touched, scaffold a real OpenSpec change.

### Sequence

1. **Derive a kebab-case change name** from the candidate (e.g. `deepen-encounter-intake`).
2. **Refuse to overwrite an existing change** without confirmation. Run `node scripts/change.mjs list` first; if the name collides, ask the user before proceeding.
3. **Scaffold.** Get the tracking issue as `/opsx:propose` step 2 does, start the change, and do everything below inside the worktree it prints:
   ```bash
   node scripts/change.mjs start <name>
   cd <printed-path>
   openspec new change <name>
   ```
   Record `Tracking issue: #<n>` in `proposal.md`.
4. **Read artifact build order:**
   ```bash
   openspec status --change <name> --json
   ```
5. **For each artifact ID in build order, fetch instructions and fill it:**
   ```bash
   openspec instructions <artifact-id> --change <name> --json
   ```
   Use the artifact-fill mapping below.
6. **Validate:**
   ```bash
   openspec validate <name>
   ```
   If it exits clean, commit the change directory as `chore(opsx): scaffold change <name>`, declare the session complete and tell the user to run `/opsx:apply`.
   If it fails, follow the **validation-failure protocol** below.

### Artifact-fill mapping (grilling output → artifact sections)

| Artifact section | Source from grilling |
|---|---|
| `proposal.md` `## Why` | Selected candidate's Problem + the deletion-test result. |
| `proposal.md` `## What Changes` | Selected candidate's Solution, summarized as the deepening. |
| `proposal.md` `## Capabilities` | Existing capability spec(s) corresponding to the deepened module, listed under Modified Capabilities. List under New Capabilities only if the deepening introduces a genuinely new behavioral surface. |
| `proposal.md` `## Impact` | Locality / leverage / test-surface gains. |
| `design.md` `## Context` | Friction analysis + dependency category from `DEEPENING.md` + what sits behind the seam. |
| `design.md` `## Decisions` | Chosen interface, with Design-It-Twice alternatives if the fan-out was run; plus a "Rejected alternatives" subsection populated **verbatim** from any rejection reasons captured in the Phase 3 transcript (`- <alternative name>: <reason>` per entry). |
| `design.md` `## Risks / Trade-offs` | Seam-discipline notes, internal-vs-external seam choices, test-replacement strategy. |
| `tasks.md` | Refactor steps, plus mandatory steps: **(a)** "delete obsolete unit tests on shallow modules," **(b)** "write new tests at the deepened module's interface" — per `DEEPENING.md` "replace, don't layer." Both steps SHALL be present in the generated `tasks.md`. |
| `specs/<capability>/spec.md` (delta) | **At least one** delta file SHALL be emitted. For a typical deepening this is a `## MODIFIED Requirements` block on the existing capability whose scenarios are **rewritten** to reflect the deepened interface (replace-don't-layer: scenarios describing the old shallow surface SHALL be replaced, not appended to). If the candidate introduces a genuinely new behavioral surface, a `## ADDED Requirements` block is used instead. |

### Validation-failure protocol (load-bearing)

If `openspec validate <name>` exits non-zero after artifact-fill:

1. Attempt **at most one** targeted fix-up pass, editing only the specific files named in the validator's error output.
2. Re-run `openspec validate <name>` **once**.
3. If it still fails:
   - **Leave the change folder `openspec/changes/<name>/` intact on disk.** Do not delete or move it.
   - Print a remediation block containing:
     - (a) the exact validator command that failed
     - (b) the verbatim stderr/stdout of the failing run
     - (c) a per-file list of every artifact the validator flagged, with the specific section or line cited next to each path
   - State explicitly: *"Phase 4 is NOT complete. Do NOT run `/opsx:apply` against this change until the listed files have been manually edited and `openspec validate <name>` exits clean."*
   - Do **not** print any "session complete" or "ready to apply" message on this path.

---

## Guardrails

- **Never write application code.** The only files this skill may modify are: `openspec/changes/<name>/**`, `openspec/config.yaml` (only if the user accepted a context-field addition during Phase 3), and `openspec/architecture/rejected.md` (only if the user accepted a whole-candidate rejection note during Phase 3). The Phase 2 HTML report is written to the OS temp dir (outside the repo), so it is exempt from this in-repo restriction.
- **Always run `openspec validate <name>`** before declaring the session complete. A clean exit is a hard precondition for the "ready for `/opsx:apply`" message.
- **Refuse to overwrite an existing change** without explicit user confirmation.
- **No `openspec/adrs/` folder** is ever created.
- **Pure-internal refactors are not eligible** — route them to `/opsx:propose` and stop.
- **Vocabulary discipline.** Use Pocock vocabulary (`module`, `interface`, `depth`, `seam`, `adapter`, `leverage`, `locality`) plus the project's domain vocabulary from `config.yaml` `context:`. Do not drift into "component," "service," "API," or "boundary."

## Final message (success path)

When `openspec validate <name>` exits clean:

> "Change `<name>` is scaffolded and validates clean. Run `/opsx:apply <name>` to start implementing, or review `openspec/changes/<name>/` first."
