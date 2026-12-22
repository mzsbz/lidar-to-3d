# Rejected deepening candidates

Append-only log of **whole-candidate** rejections from `/opsx:deepen` (Phase 3, side-effect point 3): a deepening candidate the user turned down for a load-bearing reason, recorded so the skill does not re-suggest it next session. Phase 1 reads this file before presenting candidates; a candidate that revisits an entry here is surfaced only when the friction now warrants reopening, and is marked as such in its card.

This is the local stand-in for the upstream skill's ADR-conflict callout — this harness creates no ADRs. Rejections of an *alternative interface* inside an accepted candidate do not belong here; those go into the change's `design.md` under "## Decisions" → "Rejected alternatives".

Skip ephemeral reasons ("not worth it right now") and self-evident ones. Only record what a future explorer would actually need.

## Entries

One `###` section per rejected candidate, newest last:

```markdown
### <candidate name> — YYYY-MM-DD

**Files:** the paths the candidate would have touched.
**Rejected because:** the load-bearing reason, in the user's terms.
**Would reopen if:** the condition that would make this worth re-suggesting (optional).
```

_No entries yet._
