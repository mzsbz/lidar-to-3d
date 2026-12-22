---
name: "OPSX: Raise"
description: Judge whether a finding is a new issue, and file it through the intake gate
category: Workflow
tags: [workflow, issues, intake, experimental]
---

Decide whether a finding deserves a new GitHub issue, an addition to an issue that already exists, or nothing at all — then, if you are the parent session, file it through the intake gate.

This rail supplies **judgment**. It never writes to GitHub itself. The write is `scripts/raise-issue.mjs`, the only sanctioned route to `gh-axi issue create`, and it refuses to file until the backlog has demonstrably been read. Judgment and mechanism are separate on purpose: a rail can be wrong about whether two reports are the same problem, and the gate's refusals bound the damage when it is.

**Input**: the argument after `/opsx:raise` is the finding — a sentence, a paragraph, or a path to a staged body file. It may also arrive inline from another rail (see *Called from another rail* below).

---

## Steps

1. **Read the open backlog, once.**

   ```bash
   gh issue list --state open --limit 500 --json number,title,labels,body
   ```

   One call — re-reading per candidate turns a cheap comparison into a slow one and changes nothing.

2. **Compare the finding against every open issue.** Skip issues carrying a label in the taxonomy's `excludeLabels` — those are parked notes, not backlog. What you are looking for is the *underlying problem*, not shared vocabulary: two issues describing one broken behaviour from two angles are the same issue; two issues that both mention "capture" usually are not.

3. **Emit exactly one verdict.**

   | Verdict | Meaning | What follows |
   | --- | --- | --- |
   | `file` | nothing open reports this problem | the filing proceeds, with one kind label, one area label, and a reason for every near miss |
   | `comment-on <n>` | an open issue already owns this problem and this adds to it | the body is appended to `<n>`; nothing new enters the backlog |
   | `duplicate-of <n>` | already filed; this adds nothing | stop. Nothing is filed, and nothing is closed — closing is not this rail's power |

   A `file` verdict names exactly one label from the project's `kind` set and one from its `area` set (`.raise.json`, schema below). A verdict that cannot answer "which area?" from the configured set is a verdict that is not ready.

4. **Write the title and body for a person, not for the code.** An issue is read by someone who did not do the investigation, often months later, in a list of eighty others. The gate enforces the mechanical half of this (exit 5, below); the judgment half is yours.

   **Title**: one plain sentence in ordinary words saying what is wrong. No backticks, no paths, no file extensions, no identifiers (camelCase, snake_case, or a kebab-case change slug), no `type(scope):` prefix, under 100 characters. Name the thing by what it does, not by what it is called in the source.

   | Written for the code | Written for a person |
   | --- | --- |
   | `captureHarness arm record's measurementOverride field collides in name with the spine's arm-level measurementOverride vocabulary` | `Two different things in the capture harness are both called "measurement override"` |
   | `fix(narrator): rest beats invent travel and arrival (and one third-person slip); no lint or rule covers it` | `Resting narration invents travel that never happened, and nothing checks for it` |
   | `testing-relook-prompt-variant-arms` | `The capture harness cannot run two prompt variants side by side` |

   **Body**: opens with a `## Summary` section — two to four plain sentences: what is wrong, who notices, what should happen instead. Then `## Problem` / `## Evidence`, with the anchors (`path/file.ts:120`, a command and its output) that let a later reader reproduce the finding without re-deriving it. Code vocabulary belongs from `## Problem` onward; the Summary is the part a reader can act on without opening the repository. At most one line may precede `## Summary` (a tracking issue's `Tracking issue for change …` line, or a provenance line); a comment appended with `--comment-on` is exempt.

5. **Then split by who is running.**

   **Parent session** (a standalone `/opsx:raise`, or a rail that runs in the parent — `explore`) may perform the write:

   ```bash
   # file
   node scripts/raise-issue.mjs --title "<title>" --body-file <path> \
     --label <kind> --label <area> \
     --checked 697:"reads on the docstring; this one is the log writer" \
     --checked 512:"different scripts entirely"
   # append
   node scripts/raise-issue.mjs --comment-on <n> --body-file <path>
   ```

   Add `--dry-run` first when you want to see the candidate set before committing to the acknowledgments; the dry run performs no mutation and still applies every refusal.

   **Subagent** (`propose`, `apply`, anything spawned) stages and stops. Subagents are barred from issue writes — that is a permission boundary, not a convention, and a `PreToolUse` hook (`scripts/guard-subagent-issue-writes.mjs`) refuses the attempt — so stage each finding as a numbered pair in `.raise/` at the root of the checkout you are working in, and name both paths in your report. Take the next unused number (`01`, `02`, …) so several findings in one run never overwrite each other. If `.raise/` does not exist yet, create it with a `.gitignore` containing `*`: the folder then ignores itself, and staged files never ride along in a commit.

   - `.raise/<NN>-verdict.json`
     ```json
     { "verdict": "file",
       "title": "…",
       "labels": ["bug", "engine"],
       "checked": [{ "number": 697, "reason": "…" }] }
     ```
     `issue` carries the referenced number for `comment-on` and `duplicate-of`, and is absent for `file`; `labels` and `checked` are present for `file`.
   - `.raise/<NN>-body.md` — the issue or comment body.

   The parent reads each verdict, runs the gate, and deletes the pair once it has filed it. Nothing else consumes these files.

6. **Report the outcome**: the verdict, the issue number it created or commented on, and the candidates you dismissed with why. Those reasons are the record a reviewer reads to judge whether the comparison was real.

---

## The gate's exit codes

Branch on the status, not on the prose — an unattended caller must be able to tell the refusals apart without parsing text.

| Code | Meaning | What to do |
| --- | --- | --- |
| 0 | created, commented, or dry run completed | record the number |
| 1 | usage error, unreadable body, missing or malformed `.raise.json`, failed CLI call | fix the invocation; nothing was written |
| 2 | a surfaced candidate was not acknowledged, or a reason was empty | read the candidates the gate printed, then re-run with a `--checked` for each |
| 3 | the title normalizes onto an open issue's | unconditional and unclearable. Switch to `--comment-on <n>`, or retitle only if the finding really is a different problem |
| 4 | the label set is not exactly one kind plus one area | pick from `.raise.json` |
| 5 | the title or body is not readable: the title carries code (a backtick, a path, a file extension, a `type(scope):` prefix, a camelCase, snake_case or kebab-case identifier), is a single token, or exceeds 100 characters; or the body's first heading is not a non-empty `## Summary` with at most one line before it | rewrite in plain language per step 4; every violation is listed at once |

Exit 5 is checked before the backlog is read, so an unreadable title never costs a network call, and it lists every clause it caught in one run. It is shallow on purpose: it cannot tell good prose from bad, only code from prose. Passing it is the floor, not the bar.

Exit 3 is worth understanding rather than working around. Two titles are the same once you strip one conventional-commit prefix, lowercase, collapse whitespace, and drop trailing sentence punctuation — nothing else. It is deliberately shallow so that its refusals are auditable by reading the rule.

---

## `.raise.json` — the per-project taxonomy

A repo-root file, hand-maintained, kept beside `.harness.json` rather than inside it because `harness-sync update` rewrites `.harness.json` on every pin bump. JSON has no comments, so the schema is documented here and in `scripts/README.md`:

| Key | Type | What it does |
| --- | --- | --- |
| `kind` | array of label names | the closed set a filing draws its one *kind* label from |
| `area` | array of label names | the closed set a filing draws its one *area* label from |
| `excludeLabels` | array of label names | issues carrying any of these are invisible to candidate surfacing and to triage |
| `surfaceThreshold` | number, 0–1 | similarity cutoff above which an open issue is surfaced for acknowledgment. `0.0` surfaces anything sharing a significant word — the loudest, safest setting; raise it if acknowledgment degrades to rote |

Extending a set is an edit to this file, never an ad-hoc new label, so "which area is this?" stays a question with a fixed set of valid answers.

---

## Called from another rail

Invoke this rail inline with the Skill tool as `opsx:raise` — findings are generated inside other rails, and a gate a session has to remember to run separately is a gate that gets skipped. The four hooks are conditional on there actually being something to file:

- **explore** — an exploration surfaces a filing-worthy finding. Parent-session rail, so it may write.
- **propose**, step 2 — the change's own tracking issue. A `comment-on` or `duplicate-of` verdict here means the change **adopts** that issue rather than minting a second one. A tracking issue's title is a plain sentence about the problem, never the change slug; the slug lives on the body's first line.
- **apply** — off-scope findings and surviving threads the report lists. The apply subagent stages; the parent writes.
- **archive** — the loose ends its pull request's `## Remaining threads` names. The archive subagent stages; the parent writes.

---

## Headless discipline

Consumers run this rail unattended from cron stages, so it has to terminate on its own:

- **Never `AskUserQuestion`.** There is nobody there. A question is a stall, and a stalled stage fails at its artifact gate hours later.
- **Foreground only.** No background Bash, no subagent spawn — a background job's completion does not re-invoke a print-mode turn, so its output never arrives.
- **When the comparison is genuinely ambiguous, pick `comment-on`.** It is the conservative verdict: the finding is recorded, no duplicate enters the backlog, and a human reading the issue can split it out later. `file` on a coin flip is how the backlog got this way.
- **Emit the verdict even when the answer is "nothing to file."** A stage that reports `duplicate-of` has succeeded; a stage that reports nothing has stalled, and the two must not look alike.

---

## Guardrails

- **Never `gh-axi issue create` directly.** The gate is the route. A bypass is a spec violation under `meta-issue-intake`, not a style disagreement.
- **Never close an issue.** No verdict closes anything. Tracking-issue closure belongs to `scripts/change.mjs finish`; duplicate retirement happens only in a reviewed triage pass.
- **Never invent a label.** If nothing in `kind` or `area` fits, say so and stop — the answer is a `.raise.json` edit, agreed separately.
- **Never satisfy `--checked` mechanically.** The reason string exists so that acknowledging costs about what reading the issue costs. A loop over the surfaced numbers with a filler reason technically passes the gate and defeats the entire point.
