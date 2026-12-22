---
name: "Debug"
description: "Reproduce → hypothesize → isolate → fix → regression-test a bug without guess-patching"
category: Workflow
tags: [debugging, verification, tdd]
---

Find the **root cause** before you change a line. Process over guessing.

**Input**: The argument after `/debug` describes the failure — a failing test, wrong behavior, an error, or "X is broken." Optionally a starting point (file, command, seed).

**The loop**

1. **Reproduce** — get a reliable, ideally minimal repro; capture the exact failing command and output. Deterministic logic → a focused unit test or seeded/deterministic run; stochastic or LLM-driven behavior → a seeded capture (respect any applicable rate limit; a single before/after delta is noise). No repro → gather information, don't guess.
2. **Hypothesize** — form ONE hypothesis after reading the actual code path. Don't change several things at once.
3. **Isolate** — confirm or kill it with evidence: instrument the suspected seam, or bisect (`git bisect` / binary-search the inputs) to pin where correct becomes incorrect. Loop until the cause is confirmed; state it plainly.
4. **Fix at the cause** — minimal change at the root, not a patch over the symptom. If the root cause is a wrong/missing spec, route it through `/opsx:propose` or `/opsx:deepen` rather than silently changing specified behavior.
5. **Regression test** — write a test that FAILS before the fix and PASSES after (you must have seen it fail). Proof + guard against recurrence.
6. **Verify no new red** — run the relevant suite; "passed" means no NEW failures versus the baseline (name pre-existing red).

**Guardrails**
- Reproduce before fixing; one hypothesis at a time; fix the cause, not the symptom.
- The regression test must have been seen failing before the fix.
- No guess-patching — never ship a change you can't explain the mechanism for.
- Spec-level bugs route to the change pipeline; no new red versus the baseline.
