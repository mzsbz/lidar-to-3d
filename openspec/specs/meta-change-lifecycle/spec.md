# meta-change-lifecycle Specification

## Purpose

Defines how one change travels from a tracking issue to `main`: planned and built in a treehouse worktree, archived on its own branch, and landed as one pull request holding the code, the live specs and the archived change. It exists so that specs never trail the code, unfinished work cannot be put up for merge, and every tracking issue ends with a report. `scripts/change.mjs` enforces the parts a script can check.

## Requirements

### Requirement: Every change names its tracking issue
A change's `proposal.md` SHALL contain `Tracking issue: #<number>`. Text after the number is allowed; readers use the first number. The issue SHALL come from the raise gate or be an existing issue the change adopts.

#### Scenario: Trailing text after the number
- **WHEN** `proposal.md` reads `Tracking issue: #31 (adopted)`
- **THEN** the tracking issue is 31

### Requirement: Docs and comments take a light route
A pull request that touches only documentation or code comments MAY skip the change directory and the `/opsx` commands. It SHALL still have an issue, a treehouse worktree and a pull request, and its body SHALL close the issue with `Closes #<n>`, because `change.mjs finish` does not handle it. Specs, prompts, configuration and anything that runs SHALL take the full route.

#### Scenario: Typo in a guide
- **WHEN** a pull request only corrects wording in `README.md`
- **THEN** it needs an issue, and no change directory

#### Scenario: A code fix found along the way
- **WHEN** a docs correction also needs a line of code changed
- **THEN** the whole of it goes through `/opsx:propose`

### Requirement: The tracking issue describes the proposal
Once the proposal is written, the tracking issue's body SHALL be replaced with a condensed version of it: `## Summary` in plain language, then `## Problem`, `## Proposal` and `## Consequences`.

#### Scenario: Plan finished
- **WHEN** the propose step ends
- **THEN** the issue body carries those sections rather than the text it was filed with

### Requirement: A change is worked on in a treehouse worktree
Each change SHALL live on the branch `change/<name>` in a worktree leased from treehouse by `change.mjs start`, cut from the latest `origin/main`. Worktrees SHALL NOT be created with `git worktree`.

#### Scenario: Local main is behind
- **WHEN** `change.mjs start` runs while local `main` is behind `origin/main`
- **THEN** the new worktree carries the newest `origin/main` commit

#### Scenario: Started twice
- **WHEN** `change.mjs start` runs for a change that already has a worktree
- **THEN** it prints that worktree's path and leases no other

### Requirement: Specs, code and archive land together
A change SHALL be archived on its own branch before its pull request opens, so one merge lands the code, the updated live specs and the archived change. No step of a change SHALL commit to `main` directly.

#### Scenario: Pull request merged
- **WHEN** a change's pull request merges
- **THEN** `main` holds the code, the live specs that describe it, and the change under `openspec/changes/archive/`

### Requirement: Live specs are checked beyond the change's own
Before a change is archived, all live specs SHALL be searched for what the change adds, removes or renames, and every statement it made false SHALL be corrected, in specs the change did not touch as well.

#### Scenario: Another spec counts the options
- **WHEN** a change adds a fourth option and a spec it does not modify says there are exactly three
- **THEN** that spec is corrected on the same branch

### Requirement: Unfinished work cannot open a pull request
A change's pull request SHALL be opened with `change.mjs pr`. It SHALL refuse, before pushing, when the change is not archived, a task is unticked, a requirement or scenario in the change's specs is missing from the live specs, work is uncommitted, or a finding in `.raise/` is unfiled. The push SHALL pass the repository checks and the project's gates.

#### Scenario: A task is unticked
- **WHEN** `change.mjs pr` runs and the archived `tasks.md` holds a box that is not ticked
- **THEN** it names the task, pushes nothing, and exits 1

#### Scenario: A live spec was not updated
- **WHEN** the archived change adds a requirement that the live spec does not have
- **THEN** `change.mjs pr` names the requirement and exits 1

### Requirement: The latest main is merged before the push
`change.mjs pr` SHALL merge `origin/main` into the branch before it checks and pushes, so the checks run on what will be merged. On a conflict it SHALL undo the merge and name the files.

#### Scenario: Conflict with main
- **WHEN** the merge conflicts
- **THEN** the command lists the conflicting files, leaves the worktree clean, and exits 1

### Requirement: A change is pushed once
A change's branch SHALL be pushed once, with everything in it, when its pull request opens. Later pushes SHALL only carry fixes for a failed check or a review.

#### Scenario: Pull request opened
- **WHEN** the pull request opens
- **THEN** its first CI run is not cancelled by a second push

### Requirement: The pull request reports the change as built
The title SHALL be `<type>(<scope>): land <change-name>`. The body SHALL open with one sentence saying what shipped, then `Tracking issue: #<n>`, and SHALL have `## What`, `## Verification` and `## Remaining threads`. Departures from the design SHALL be listed under `## What`. The body SHALL be corrected when later commits change what will merge.

#### Scenario: Build departs from the design
- **WHEN** the code does something the design did not say
- **THEN** `## What` carries an `### As-built notes for review` entry for it

#### Scenario: Fix after a review
- **WHEN** a fix is pushed after the pull request opened
- **THEN** `change.mjs pr` updates the open pull request's body instead of opening another

### Requirement: Pull requests do not close issues by keyword
The pull request of a change SHALL NOT use `Closes`, `Fixes` or `Resolves` on an issue in its body. `change.mjs finish` closes the tracking issue, so that every issue gets its report.

#### Scenario: Keyword in the body
- **WHEN** `change.mjs pr` is given a body containing `Fixes #31`
- **THEN** it refuses and says so

### Requirement: A fix after archiving keeps specs and code together
When a review or a failed check changes behaviour after the change is archived, the fix SHALL update the code, the live spec and the archived copy in one commit. The change SHALL stay archived.

#### Scenario: Reviewer asks for different behaviour
- **WHEN** a requested change alters a scenario
- **THEN** the same commit alters it in the code, in `openspec/specs/` and in the archived change

### Requirement: The parent session watches the open pull request
After the pull request opens, the parent session SHALL run `scripts/watch-pr.sh` until it reports. It SHALL send a failed check, requested changes or a conflict with `main` to the apply subagent, close out on a merge, and hand anything else to the user. A check that never starts SHALL NOT be read as green.

#### Scenario: A check fails
- **WHEN** the watch prints `CHECKS_FAILED <names>`
- **THEN** the apply subagent gets the names, and the watch is armed again with the failed head commit so the same failure does not fire twice

#### Scenario: Another change landed first
- **WHEN** the watch prints `CONFLICT`
- **THEN** the apply subagent merges `main` into the branch, keeping what both changes meant, and runs `change.mjs pr` again

#### Scenario: No check registers
- **WHEN** the watch prints `CHECKS_MISSING`
- **THEN** the parent tells the user and stops

### Requirement: Every tracking issue ends with a report
After the merge, `change.mjs finish` SHALL comment on the tracking issue with the pull request number, the archive path and the as-built body, then close it as completed. It SHALL work from GitHub and the repository alone, so any later session can run it.

#### Scenario: Nobody was watching the merge
- **WHEN** a later session runs `/opsx:archive` for a change whose pull request is already merged
- **THEN** it runs `change.mjs finish` and the issue is closed with its report

#### Scenario: Run twice
- **WHEN** `finish` finds its report already on the issue
- **THEN** it does not post it again

### Requirement: Closing out never discards work
`change.mjs finish` SHALL refuse, before removing anything, when the pull request is not merged, the worktree has uncommitted work or unfiled findings, or the branch has a commit the pull request did not contain.

#### Scenario: A commit was never pushed
- **WHEN** `change/<name>` holds a commit that is not in the merged pull request
- **THEN** `finish` refuses, and the worktree and branch remain

### Requirement: Superseded or dropped issues say why
A tracking issue whose change is superseded or dropped SHALL be closed as not planned, with a comment that opens `Superseded by #<n>.` or `Dropped.` and has a `## Why` section.

#### Scenario: Superseded issue
- **WHEN** a new issue replaces an open one
- **THEN** the old one is closed as not planned with a comment naming the new one and why

### Requirement: Squash settings keep the report in history
The GitHub repository SHALL squash-merge with `PR_TITLE` as the subject and `PR_BODY` as the message, so the as-built report becomes the commit on `main`.

#### Scenario: Branch with several commits
- **WHEN** a change with several commits is squash-merged
- **THEN** `main` gains one commit whose message is the pull request's title and body

### Requirement: Modelling goes to the modelling agent
Tasks that need modelling judgment SHALL be done by the `modeller` subagent, whose definition sets a higher effort than that of `apply`. `tasks.md` SHALL name the owner of each group that is not for `apply`. The `apply` subagent SHALL stop at such a group and report, and the parent SHALL hand it over.

#### Scenario: A group for the modeller
- **WHEN** `apply` reaches a group whose heading names `modeller`
- **THEN** it commits, reports and leaves the group's boxes unticked

#### Scenario: The definition is not available
- **WHEN** the parent session does not offer `modeller` as a type of agent
- **THEN** the parent makes it available or asks the user, and does not give the tasks to an agent at another effort
