# Architecture vocabulary (vendored)

Architectural vocabulary and methodology for the `openspec-deepen` skill (`/opsx:deepen`). Vendored from Matt Pocock's `improve-codebase-architecture` skill.

## Provenance

- **Upstream repository:** [mattpocock/skills](https://github.com/mattpocock/skills)
- **Upstream path:** [`skills/engineering/improve-codebase-architecture/`](https://github.com/mattpocock/skills/tree/main/skills/engineering/improve-codebase-architecture)
- **Vendored commit SHA:** `694fa30311e02c2639942308513555e61ee84a6f`

## Files

- [`LANGUAGE.md`](LANGUAGE.md) — Vocabulary (module / interface / depth / seam / adapter / leverage / locality) and principles (deletion test, replace-don't-layer, etc.).
- [`DEEPENING.md`](DEEPENING.md) — Dependency categories, seam discipline, and the replace-don't-layer testing strategy.
- [`INTERFACE-DESIGN.md`](INTERFACE-DESIGN.md) — The "Design It Twice" parallel sub-agent fan-out for exploring interface alternatives.
- [`HTML-REPORT.md`](HTML-REPORT.md) — Self-contained HTML report scaffold (Tailwind + Mermaid), diagram patterns, and styling/tone for the Phase 2 candidate review.
- [`rejected.md`](rejected.md) — not vendored. Local log of load-bearing candidate rejections, appended to by `/opsx:deepen` Phase 3 so a rejected candidate is not re-suggested next session.

The upstream `SKILL.md` is **not** vendored — its body is adapted into the OpenSpec-specific skill at `.claude/skills/openspec-deepen/SKILL.md`.

## Local edits to vendored content

Methodology text is verbatim. Two mechanical edits:

- `HTML-REPORT.md` scaffold `<title>`: the upstream placeholder used doubled curly braces; it reads `REPO NAME` here, because harness-synced files are template-token-free by rule.
- No cross-reference rewrites were needed for sister-skill paths: the vendored docs link only to co-located files. The upstream `SKILL.md` references `../grill-with-docs/CONTEXT-FORMAT.md` and `../grill-with-docs/ADR-FORMAT.md`, but `SKILL.md` is adapted — not vendored — so those references are re-pointed in the adapted skill rather than rewritten here.

Two upstream references point at doc systems this harness does not have. Both are re-pointed at the skill level, not edited in the vendored files:

- `INTERFACE-DESIGN.md` step 2 tells you to include "CONTEXT.md vocabulary" in each sub-agent brief. There is no `CONTEXT.md`; the project's domain language lives in the `context:` field of `openspec/config.yaml`. Read the instruction as naming that field.
- `HTML-REPORT.md`'s "ADR callout" maps to the [`rejected.md`](rejected.md) mechanism below — this harness creates no ADRs. The adapted `SKILL.md` Phase 2 carries the re-pointed wording.

## Side-effect re-mapping (in the deepen skill)

Pocock's upstream skill writes to `CONTEXT.md` (project glossary) and `docs/adr/` (Architecture Decision Records). This harness has no parallel doc system; the `openspec-deepen` skill re-points each side-effect point to existing OpenSpec storage:

| Upstream side-effect (Pocock) | Re-mapped to |
|---|---|
| Domain term added during grilling → `CONTEXT.md` | Term added to the `context:` field of `openspec/config.yaml` |
| Load-bearing rejected decision (active change) → ADR | `design.md` "## Decisions" → "Rejected alternatives" subsection |
| Load-bearing rejected candidate (no change created) → ADR | Append a note to `openspec/architecture/rejected.md` |

Because these reference points are kept inside the OpenSpec change pipeline, no `openspec/adrs/` folder is introduced.

## Updating

To re-vendor (e.g., after upstream methodology updates), re-copy the changed docs verbatim, re-apply the mechanical edits listed above, record the new commit SHA, and re-list any cross-reference rewrites or skill-level re-mappings that become necessary. Larger methodology shifts that reshape the adapted `SKILL.md` warrant a tracked OpenSpec change; a verbatim doc refresh can be done in-place.
