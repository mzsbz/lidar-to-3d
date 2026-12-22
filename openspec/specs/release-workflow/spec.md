# release-workflow Specification

## Purpose

Defines the harness-layer workflow ergonomics that sit on top of the release contract: the `/release` slash command (`.claude/commands/release.md`) that drives `scripts/release.mjs` end-to-end through chat without ever letting its readline prompts fire. These are workflow ergonomics only. What the mutating run does to the repository (which manifests get bumped, what the CHANGELOG section looks like, which artifacts are built) is project-specific and is filled in when the project's release contract is fixed; the gates the script refuses to run past — no in-flight change, no `change/*` branch, a clean tree, on `main`, and `main` not behind `origin/main` — are part of the contract this capability assumes.

## Requirements

### Requirement: /release slash command drives the release script through chat
A slash command SHALL exist at `.claude/commands/release.md` named `/release`. The command SHALL drive `scripts/release.mjs` end-to-end through the chat flow without ever letting the script's stdin readline prompts fire. The command SHALL always invoke the script with the flag corresponding to whichever readline prompt would otherwise appear.

#### Scenario: Readline prompts never fire
- **WHEN** any script invocation initiated by `/release` runs to completion or to failure
- **THEN** neither of the two readline prompts (`Bump level (patch/minor/major)?`, `Push commit and tag to origin? (y/N)`) is reached, because the corresponding flag was passed in every case

### Requirement: Pre-flight stops on unfinished work
Before invoking the script, the command SHALL check for each of these, ask the user to resolve what it finds, and not invoke the script until it is resolved:

- directories under `openspec/changes/` other than `archive/` (in-flight changes)
- non-empty `git status --porcelain` output
- open pull requests whose head branch matches `change/*` (`npx -y gh-axi pr list --state open`), which must land or close before a release

#### Scenario: Pre-flight blocks on in-flight change
- **WHEN** the user invokes `/release` while `openspec/changes/foo-bar/` exists as an in-flight change directory
- **THEN** the command lists `foo-bar` as an in-flight change in chat
- **AND** asks how to resolve it before proceeding
- **AND** does NOT invoke `node scripts/release.mjs` until the in-flight directory has been archived or removed

#### Scenario: Pre-flight blocks on an open change PR
- **WHEN** the user invokes `/release` while an open pull request has a head branch matching `change/*`
- **THEN** the command surfaces that PR's number, title, and branch in chat and stops
- **AND** does NOT invoke `node scripts/release.mjs` until there are zero open `change/*` pull requests

#### Scenario: Pre-flight blocks on dirty tree
- **WHEN** the user invokes `/release` while `git status --porcelain` produces non-empty output
- **THEN** the command surfaces the porcelain output in chat
- **AND** asks the user to commit or stash before continuing
- **AND** does NOT invoke `node scripts/release.mjs` until the working tree is clean

### Requirement: Pre-flight fetches origin/main
The command SHALL run `git fetch origin main` before invoking the script, so the script's fetch-free `origin/main` sync comparison runs against fresh remote-tracking refs. If the fetch fails, the command SHALL tell the user the check will run against a stale `origin/main` and SHALL ask whether to continue.

#### Scenario: Fetch precedes script invocation
- **WHEN** the user invokes `/release` with all pre-flight conditions otherwise satisfied
- **THEN** the command runs `git fetch origin main` before the first `node scripts/release.mjs` invocation

#### Scenario: Offline fetch failure asks before continuing
- **WHEN** `git fetch origin main` fails during pre-flight (e.g. offline)
- **THEN** the command tells the user the sync check will compare against a stale `origin/main`
- **AND** asks whether to continue before invoking the script

### Requirement: Pre-flight requires green project gates
The command SHALL run `sh scripts/project.sh gates` before the first dry-run pass and SHALL require it fully green — deliberately stricter than the repository's "no NEW failures" baseline. On any failure, the command SHALL surface the failing output verbatim in chat and SHALL NOT proceed; the user MAY explicitly override (e.g. "release anyway"), which the command SHALL acknowledge in chat before continuing.

#### Scenario: Verification failure blocks the release
- **WHEN** `sh scripts/project.sh gates` fails in the pre-flight
- **THEN** the command surfaces the failing output verbatim in chat
- **AND** does NOT invoke `node scripts/release.mjs`

#### Scenario: Explicit user override proceeds past failed verification
- **WHEN** verification has failed and the user explicitly answers to release anyway
- **THEN** the command acknowledges the override in chat
- **AND** proceeds to the dry-run passes

### Requirement: Change-branch offenders are surfaced with recovery
The script itself refuses to run while any local branch matches `change/*`, which every change worktree has. When it aborts naming such offenders, the command SHALL surface each offender slug in chat and SHALL offer `/opsx:archive <slug>` before re-running. The command SHALL NOT re-run the script until it exits clean.

#### Scenario: Script-reported change-branch offenders are surfaced with recovery
- **WHEN** the user invokes `/release` and the script aborts naming a `change/*` branch
- **THEN** the command surfaces each offender slug in chat
- **AND** offers `/opsx:archive <slug>`
- **AND** does NOT re-run `node scripts/release.mjs` until the script exits clean

### Requirement: Two dry runs precede the mutating run
The command SHALL first invoke the script with `--dry-run` alone, surface the recommendation, and ask the user to choose `patch`, `minor`, or `major`. It SHALL then invoke `--dry-run --bump=<picked> --summary-file=<absolute-path>`, surface the full output, and ask for explicit confirmation before the mutating run.

#### Scenario: Dry-run precedes mutating run
- **WHEN** the user invokes `/release` with a clean tree and no in-flight changes
- **THEN** the command first invokes `node scripts/release.mjs --dry-run` (no bump flag) and surfaces the recommendation analysis in chat
- **AND** asks the user to pick `patch`, `minor`, or `major`
- **AND** then invokes `node scripts/release.mjs --dry-run --bump=<picked> --summary-file=<path>` (with `<picked>` taken from the user's chat answer) and surfaces the full plan (recommendation analysis, would-be CHANGELOG section, would-be commit message including the summary body, file list) in chat
- **AND** does NOT invoke the mutating run until the user explicitly confirms the full-plan dry-run output

### Requirement: The user reviews the release summary
The command SHALL compose a one-sentence, plain-language summary of the release from the archived-change list, write it to a scratchpad file using the Write tool (no shell interpolation), and surface the exact file content in chat. If the user wants a different summary, the command SHALL rewrite the file and re-run the full-plan dry-run. The mutating run SHALL use the file byte-identical to what the user reviewed.

#### Scenario: Command composes and passes a release summary via file
- **WHEN** the user has picked a bump level and the command proceeds to the dry-run pass-2 and the mutating run
- **THEN** the command composes a one-sentence, plain-language summary of the release from the archived-change list, writes it to a scratchpad file with the Write tool, and surfaces the exact file content in chat
- **AND** passes the same absolute path as `--summary-file=<path>` on both `node scripts/release.mjs --dry-run --bump=<picked>` and `node scripts/release.mjs --bump=<picked> --no-push`
- **AND** the file content is byte-identical across the two invocations
- **AND** the user sees the full would-be commit message (subject `chore(release): v<new>` plus the summary body) in the dry-run output before confirming the mutating run

### Requirement: The mutating run does not push
On confirmation, the command SHALL invoke the script with `--bump=<picked> --no-push --summary-file=<same absolute path>`.

#### Scenario: Mutating run uses --no-push
- **WHEN** the user has approved the dry-run plan and the command invokes the mutating script run
- **THEN** the script invocation is exactly `node scripts/release.mjs --bump=<picked> --no-push --summary-file=<path>`
- **AND** the script never prompts for push via stdin during this invocation

### Requirement: The push is decided in chat
After the mutating run, the command SHALL surface the resulting tag name, commit SHA, and remote in chat and SHALL ask the user whether to push. On an affirmative answer (`y`, `yes`), it SHALL run `git push origin HEAD v<new>` as one operation. On any other answer, it SHALL leave the tag local and remind the user how to push it later.

#### Scenario: Push decision happens in chat
- **WHEN** the mutating script run has created the local tag `v<new>`
- **THEN** the command surfaces the new tag name, the commit SHA, and the remote (`origin`) in chat
- **AND** asks the user whether to push
- **AND** on `y` / `yes`, runs `git push origin HEAD v<new>` as one operation
- **AND** on any other answer, leaves the tag local and prints the exact `git push origin HEAD v<new>` command for later

### Requirement: A hook failure is shown, not bypassed
When a pre-commit hook fails during the release commit, the command SHALL surface the hook's output in chat and SHALL NOT bypass the hook.

#### Scenario: Hook failure during release commit stays in context
- **WHEN** the mutating script run exits non-zero because a pre-commit hook failed during the `chore(release): v<new>` commit
- **THEN** the command surfaces the hook's stdout and stderr verbatim in chat before suggesting next steps
- **AND** does NOT re-run the script blindly or amend a non-existent commit
- **AND** does NOT pass `--no-verify` to bypass the hook

### Requirement: The command file has one section per step
The command SHALL be organized as named sections mirroring its flow: pre-flight, change-branch/worktree offenders, dry-run pass 1, dry-run pass 2, mutating run, push decision, hook failure, guardrails. What the mutating run actually does to the repository SHALL be marked as a fill-in at scaffold time. The command file is the project's own from then on: a harness update does not touch it.

#### Scenario: A project adds its own release step
- **WHEN** a project adds a step to `/release`
- **THEN** the step goes inside the section that owns it
- **AND** a later harness update leaves it in place
