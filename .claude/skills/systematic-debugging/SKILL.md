---
name: systematic-debugging
description: Find the root cause of a bug through a disciplined reproduce → hypothesize → isolate → fix → regression-test loop. Use when a test fails, behavior is wrong, or something is broken and you need to debug it without guess-patching.
license: MIT
metadata:
  author: opsx-rails
  version: "1.0"
---

Find the **root cause** before you change a line. Process over guessing. A fix that isn't pinned to a confirmed cause and proven by a test is a guess wearing a fix's clothes.

**Input**: A description of the failure — a failing test, wrong behavior, an error, or "X is broken." Optionally a starting point (file, command, seed).

---

## The loop

### 1. Reproduce

A bug you can't reproduce, you can't fix. Get a reliable, ideally minimal repro and capture the exact failing command and its output verbatim.

- Deterministic logic: a focused unit test, or a seeded/deterministic run that exhibits it reliably.
- Wire / contract shape: the failing schema, parity, or integration-test assertion.
- Stochastic or LLM-driven behavior: a seeded capture through the harness — honor any applicable rate limit; remember a single before/after delta is sampling noise, not a repro.
- If you cannot reproduce it, say so and stop — gather more information rather than guessing at a fix.

### 2. Hypothesize (one at a time)

Form **one** hypothesis about the root cause. Read the actual code path end to end before theorizing. Resist the urge to change several things at once — that destroys the signal.

### 3. Isolate

Confirm or kill the hypothesis with evidence, not intuition:

- **Instrument** — add logging / assertions at the suspected seam and watch the values.
- **Bisect** — `git bisect`, or binary-search the input space / code path, to pin where correct becomes incorrect.
- If the hypothesis is killed, return to step 2 with what you learned. Loop until the cause is confirmed.

State the confirmed root cause plainly — the actual cause, not a symptom.

### 4. Fix at the cause

Make the minimal change at the root cause. Do not patch over a symptom (e.g. clamping a bad value downstream) when the cause is upstream.

If the root cause is that a **spec is wrong or missing** — the behavior described in `openspec/specs/` is itself the bug — stop and route it through the change pipeline (`/opsx:propose` or `/opsx:deepen`) rather than silently changing specified behavior. A code bug whose fix doesn't touch a spec scenario can be fixed directly.

### 5. Regression test (the proof)

Write a test that **fails before the fix and passes after** — you must have seen it fail. This is both the proof the fix works and the guard against recurrence. Type it by change kind (unit test, contract/parity test, etc.), consistent with the project's verification convention.

### 6. Verify no new red

Run the relevant suite. "Passed" means **no NEW failures versus the baseline** — `main` may already carry known red; name those so they aren't attributed to your fix.

---

## Output

```
## Debug: <one-line bug summary>

**Repro:** <command> → <observed failure>
**Root cause:** <the confirmed cause, plainly stated>
**Fix:** <what changed and why it's at the cause, not the symptom>
**Regression test:** <test name> — failed before (verified), passes after
**Verify:** ✓ No new red (baseline: <named pre-existing failures, if any>)
```

## Guardrails

- **Reproduce before fixing.** No repro → gather information, don't guess.
- **One hypothesis at a time.** Confirm it with instrumentation or bisection before changing code.
- **Fix the cause, not the symptom.**
- **The regression test must have been seen failing** before the fix — otherwise it proves nothing.
- **No guess-patching** — never ship a change you can't explain the mechanism for.
- **Spec-level bugs route to the change pipeline**, they aren't silently coded around.
- **No new red** versus the baseline; name pre-existing failures.
