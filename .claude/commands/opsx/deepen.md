---
name: "OPSX: Deepen"
description: Find architectural friction and turn it into a scaffolded OpenSpec change (vendored from mattpocock/skills)
category: Workflow
tags: [workflow, architecture, deepen, experimental]
---

Find architectural **friction** in the codebase and turn it into a scaffolded OpenSpec change. Use when a module feels **shallow**, the test surface is awkward, or related modules feel tangled — and you want the result tracked through the same lifecycle as every other change.

I'll run a four-phase session and end with an `openspec validate`-clean change folder ready for `/opsx:apply`.

---

**Input**: Optionally specify a hint after `/opsx:deepen` (e.g., a folder, capability name, or short description of where the friction lives). If omitted, I'll explore the whole repo.

**Steps**

1. **Phase 1 — Explore (vocabulary first)**

   Read in order:
   - `openspec/architecture/LANGUAGE.md` — architectural vocabulary (mandatory, before anything else).
   - The `context:` field of `openspec/config.yaml` — project domain glossary.
   - `openspec/architecture/rejected.md` if it exists — prior rejected candidates to avoid re-suggesting.

   Then walk the codebase via the `Agent` tool with `subagent_type=Explore` and `model: opus`. Use only Pocock vocabulary (`module`, `interface`, `depth`, `seam`, `adapter`, `leverage`, `locality`) — not "component," "service," or "boundary." Apply the **deletion test** to anything suspected of being shallow.

2. **Phase 2 — Present candidates as an HTML report (no interfaces yet)**

   Write a self-contained HTML file to the OS temp dir (`$TMPDIR`, else `/tmp`) at `<tmpdir>/architecture-review-<timestamp>.html`, then open it (`start`/`open`/`xdg-open`) and report the absolute path — nothing lands in the repo. Tailwind + Mermaid via CDN; each candidate is a card. Full scaffold/diagram/styling guidance in `openspec/architecture/HTML-REPORT.md`.

   **Each** candidate card shows:
   - **Files** — paths/modules involved
   - **Problem** — current friction (in vocabulary)
   - **Solution** — plain-English deepening (no type signatures)
   - **Benefits** — locality / leverage / test-surface gains
   - **Before / After diagram** — side-by-side, shallow → deep
   - **Recommendation strength** — `Strong` / `Worth exploring` / `Speculative` badge

   Mark any candidate that revisits a note in `openspec/architecture/rejected.md` (the local stand-in for upstream's ADR-conflict callout). Close with a **Top recommendation** section. Do **not** propose any interface during this phase. After the file is written and opened, ask which candidate to explore. Wait for the user's pick.

3. **Phase 3 — Grilling loop**

   Once the user picks, walk the design tree: constraints, dependency category (`openspec/architecture/DEEPENING.md`), what sits behind the seam, what tests survive.

   Three side-effect points:
   - **New domain term named** → offer to add it to `openspec/config.yaml` `context:` (explicit offer; user may decline).
   - **Active-change rejected alternative** → record verbatim in the conversation transcript; flush into the eventual `design.md` "## Decisions" → "Rejected alternatives" during Phase 4 artifact-fill (the change folder doesn't exist yet at this point).
   - **Whole-candidate rejection** → offer to append a note to `openspec/architecture/rejected.md` (lazy-create) so the candidate isn't re-suggested next session.

   **Forbidden:** never create an `openspec/adrs/` folder.

   **Optional fan-out:** if the user wants alternative interface designs, follow `openspec/architecture/INTERFACE-DESIGN.md` — spawn 3+ sub-agents in parallel via the `Agent` tool **in a single message**, all with `subagent_type: "general-purpose"` (Explore and Plan are not permitted for design fan-out). Compare by **depth**, **locality**, and **seam placement**, then give an opinionated recommendation.

   **Pure-internal refactor route:** if grilling concludes no behavioral surface is touched (no scenario in any existing capability spec would be rewritten, no new behavioral surface introduced), **stop before Phase 4**. Do not call `openspec new change`. Tell the user to use `/opsx:propose` instead, or handle as an untracked refactor.

4. **Phase 4 — Hand off to the OpenSpec change pipeline**

   When a behavioral surface IS touched:

   ```bash
   node scripts/change.mjs start <name>                 # worktree; work inside it (tracking issue first, as in /opsx:propose)
   openspec new change <name>                           # scaffold (kebab-case; refuse to overwrite)
   openspec status --change <name> --json               # build order
   openspec instructions <artifact-id> --change <name> --json   # per-artifact
   openspec validate <name>                             # MUST exit clean
   ```

   Fill artifacts using the mapping in `.claude/skills/openspec-deepen/SKILL.md` — including the mandatory `tasks.md` steps to **delete obsolete unit tests on shallow modules** and **write new tests at the deepened module's interface** (per `DEEPENING.md` "replace, don't layer"). Emit at least one delta spec file (`## MODIFIED Requirements` rewriting scenarios for the deepened interface, or `## ADDED Requirements` for a new behavioral surface).

   **Validation-failure protocol:** at most one targeted fix-up pass; if it still fails, leave the change folder intact, print the validator command + verbatim error + per-file flag list, state explicitly that Phase 4 is NOT complete, and do **not** recommend `/opsx:apply`.

**Output (success path)**

```
## Deepen Session Complete

**Change:** <name>
**Capability:** <existing or new capability>
**Files touched outside the change folder:** <none, or config.yaml, or rejected.md>

`openspec validate <name>` ✓ clean

Run `/opsx:apply <name>` to start implementing.
```

**Guardrails**
- Never write application code — only `openspec/changes/<name>/**`, optionally `openspec/config.yaml`, optionally `openspec/architecture/rejected.md`.
- Always run `openspec validate <name>` before declaring the session complete.
- Refuse to overwrite an existing change name without confirmation.
- Vocabulary discipline: Pocock terms + project domain terms; nothing else.
- Pure-internal refactors stop before Phase 4 and route to `/opsx:propose`.
