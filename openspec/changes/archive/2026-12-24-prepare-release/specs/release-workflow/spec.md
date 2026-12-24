# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: The push is decided in chat`
- TO: `### Requirement: Publishing is decided in chat`

## MODIFIED Requirements

### Requirement: Two dry runs precede the mutating run
The command SHALL first invoke the script with `--dry-run` alone and surface its report. Unless it is the first release, it SHALL ask the user to choose `patch`, `minor`, or `major`. It SHALL then invoke the dry run with the notes, and the level if there is one, surface the full output, and ask for explicit confirmation before the mutating run.

#### Scenario: Dry-run precedes mutating run
- **WHEN** the user invokes `/release` with a clean tree and no in-flight changes, and a release exists already
- **THEN** the command first invokes `node scripts/release.mjs --dry-run` (no bump flag), surfaces the report in chat and recommends a level
- **AND** asks the user to pick `patch`, `minor`, or `major`
- **AND** then invokes `node scripts/release.mjs --dry-run --bump=<picked> --notes-file=<path>` (with `<picked>` taken from the user's chat answer) and surfaces the full plan (report, would-be CHANGELOG section, commands with the commit message and the tag) in chat
- **AND** does NOT invoke the mutating run until the user explicitly confirms the full-plan dry-run output

#### Scenario: The first release has no level to pick
- **WHEN** the user invokes `/release` and no release exists yet
- **THEN** the command names the version from `pyproject.toml` as the one to release
- **AND** passes no `--bump` in any invocation

### Requirement: Publishing is decided in chat
After the mutating run, the command SHALL surface the resulting tag name, commit SHA, and remote in chat and SHALL ask the user whether to push the release and create its page on GitHub. One yes that names both is enough. On a yes it SHALL run `git push --atomic origin HEAD v<new>` as one operation, and after that succeeded create the release page for the existing tag with the reviewed notes. On any other answer, it SHALL do neither and print both commands for later.

#### Scenario: Push decision happens in chat
- **WHEN** the mutating script run has created the local tag `v<new>`
- **THEN** the command surfaces the new tag name, the commit SHA, and the remote (`origin`) in chat
- **AND** asks the user whether to push and to publish the release page
- **AND** on `y` / `yes`, runs `git push --atomic origin HEAD v<new>` as one operation, then `gh release create v<new> --verify-tag` with a title and the notes file
- **AND** on any other answer, leaves the tag local and prints the exact commands for later

#### Scenario: The push fails
- **WHEN** the push is refused, by the pre-push hook or by GitHub
- **THEN** neither the commit nor the tag is on GitHub, and the command creates no release page

#### Scenario: The release page fails after the push
- **WHEN** the push succeeded and creating the release page fails
- **THEN** the command shows the error and repeats only the creation of the page

### Requirement: The command file has one section per step
The command SHALL be organized as named sections mirroring its flow: pre-flight, change-branch/worktree offenders, dry-run pass 1, dry-run pass 2, mutating run, publishing, failure during the mutating run, guardrails. The command file is the project's own: a harness update does not touch it.

#### Scenario: A project adds its own release step
- **WHEN** a project adds a step to `/release`
- **THEN** the step goes inside the section that owns it
- **AND** a later harness update leaves it in place

## REMOVED Requirements

### Requirement: /release slash command drives the release script through chat
**Reason**: The script has no prompts any more, so there are none to suppress.
**Migration**: "/release drives a script that asks nothing".

### Requirement: Pre-flight fetches origin/main
**Reason**: The script now compares the tags with GitHub, so a release without a connection is not possible, and asking whether to continue would lead nowhere.
**Migration**: "Pre-flight fetches main and the tags".

### Requirement: The user reviews the release summary
**Reason**: Notes for users replace the one-sentence summary.
**Migration**: "The user reviews the release notes" and "The notes are written for people who use the tool". `--notes-file` replaces `--summary` and `--summary-file`.

### Requirement: The mutating run does not push
**Reason**: The script cannot push any more, so `--no-push` is gone.
**Migration**: "A prepared release is not pushed".

## ADDED Requirements

### Requirement: /release drives a script that asks nothing
A slash command SHALL exist at `.claude/commands/release.md` named `/release`. The command SHALL drive `scripts/release.mjs` end-to-end through the chat flow, inside the project's dev shell. The script SHALL NOT ask anything and SHALL NOT push: every decision is an option, and a missing one stops it with a message that names the option.

#### Scenario: A missing option is named, not asked for
- **WHEN** the script runs without an option it needs, and nothing is there to answer a question
- **THEN** it exits non-zero and names the missing option instead of waiting for an answer

### Requirement: Pre-flight fetches main and the tags
The command SHALL run `git fetch --tags origin main` before invoking the script, so that the script compares against what is on GitHub now. If the fetch fails, the command SHALL show the error and stop.

#### Scenario: Fetch precedes script invocation
- **WHEN** the user invokes `/release` with all pre-flight conditions otherwise satisfied
- **THEN** the command runs `git fetch --tags origin main` before the first invocation of the script

#### Scenario: A failed fetch stops the release
- **WHEN** `git fetch --tags origin main` fails during pre-flight (e.g. offline)
- **THEN** the command shows the error and does not invoke the script
- **AND** asks the user to say when to try again

### Requirement: The user reviews the release notes
The command SHALL write the notes to a scratchpad file using the Write tool (no shell interpolation), and surface the exact file content in chat. If the user wants other notes, the command SHALL rewrite the file and re-run the full-plan dry-run. The mutating run and the release page SHALL use the file byte-identical to what the user reviewed.

#### Scenario: The reviewed file is the one that is released
- **WHEN** the version is settled and the command proceeds to the dry-run pass-2 and the mutating run
- **THEN** the command composes the notes, writes them to a scratchpad file with the Write tool, and surfaces the exact file content in chat
- **AND** passes the same absolute path as `--notes-file=<path>` on both the dry run and the mutating run
- **AND** the file content is byte-identical across the two invocations and the release page
- **AND** the user sees the full would-be CHANGELOG section and commit message in the dry-run output before confirming the mutating run

### Requirement: A prepared release is not pushed
On confirmation, the command SHALL invoke the script with the options of the confirmed dry run, without `--dry-run`. The script SHALL leave `origin` as it was, and SHALL print the command that pushes the release.

#### Scenario: A prepared release is only local
- **WHEN** a release has been prepared
- **THEN** the commit and the tag exist only locally, and `origin` has the same branches and tags as before
- **AND** the push command that the script printed publishes both

### Requirement: The command recommends a level
Before the user picks a level, the command SHALL recommend one and give the reason. While the version starts with 0, new abilities or changed behaviour call for `minor`, and pure fixes for `patch`.

#### Scenario: Only fixes since the last release
- **WHEN** the version is 0.1.0 and every change archived since `v0.1.0` only fixes something
- **THEN** the command recommends `patch` and says why, and the user may still pick another level

### Requirement: The notes are written for people who use the tool
The notes SHALL be a short text in plain words that says what is new and what the known problems are. The archived changes that the script lists and the open issues are the material for it, and SHALL NOT be published as a list.

#### Scenario: Notes for a release
- **WHEN** the command writes the notes
- **THEN** they name what a user of the tool can do or will notice, and the known problems that a user can run into
- **AND** they hold no list of internal changes, no path of a developer's machine, and only full links, because the release page cannot follow relative ones

### Requirement: The first release keeps the version, later ones raise it
While no `v*` tag exists, the script SHALL release the version in `pyproject.toml` as it is and refuse `--bump`. Once one exists, a release SHALL need `--bump=patch|minor|major`, which raises the version of the newest tag. After a release, `pyproject.toml`, `uv.lock` and the tag SHALL name the same version, and the lock file SHALL still be up to date.

#### Scenario: First release
- **WHEN** no `v*` tag exists, `pyproject.toml` says 0.1.0, and the script runs with notes and no `--bump`
- **THEN** it creates the tag `v0.1.0` and leaves `pyproject.toml` and `uv.lock` unchanged

#### Scenario: A bump for the first release
- **WHEN** no `v*` tag exists and the script is given `--bump=minor`
- **THEN** it changes nothing, exits non-zero, and says that the first release is the version already there

#### Scenario: Second release
- **WHEN** `v0.1.0` has been published and the script runs with notes and `--bump=minor`
- **THEN** `pyproject.toml` and `uv.lock` both say 0.2.0, uv accepts the lock file as up to date, and the tag is `v0.2.0`

#### Scenario: A later release without a bump
- **WHEN** a `v*` tag exists and the script gets notes but no `--bump`
- **THEN** it changes nothing, exits non-zero, and names `--bump`

### Requirement: What does not fit together stops a release before its first change
Before it changes anything, the script SHALL stop, name the problem and exit non-zero when: the `v*` tags here and on `origin` differ, or `origin` cannot be asked; the version in `pyproject.toml` is not the one of the newest tag; `uv.lock` is not up to date; `CHANGELOG.md` exists without its title at the top; or the notes are missing or empty. This holds for a dry run too.

#### Scenario: The tag exists already
- **WHEN** `v0.1.0` exists only locally or only on `origin`, and `pyproject.toml` says 0.1.0
- **THEN** the script changes nothing, exits non-zero, and names the tag and where it is missing

#### Scenario: The version was changed by hand
- **WHEN** the newest tag is `v0.1.0` and `pyproject.toml` says 0.3.0
- **THEN** the script changes nothing, exits non-zero, and names both versions

#### Scenario: The lock file is behind
- **WHEN** `uv.lock` holds another version of the project than `pyproject.toml`
- **THEN** the script changes nothing and exits non-zero

#### Scenario: Origin cannot be reached
- **WHEN** the tags on `origin` cannot be read
- **THEN** the script changes nothing and exits non-zero

#### Scenario: The changelog has another shape
- **WHEN** `CHANGELOG.md` does not begin with the title `# Changelog`
- **THEN** the script changes nothing and exits non-zero

#### Scenario: No notes
- **WHEN** the script is to release and `--notes-file` is left out, names no file, or names one that holds only white space
- **THEN** it changes nothing and exits non-zero

### Requirement: The report lists what the notes can draw on
A dry run without other options SHALL print the current version, the newest tag or that there is none, and the changes archived since that tag. For a first release these are all archived changes. The list SHALL NOT get into `CHANGELOG.md`, the commit or the tag.

#### Scenario: Report before a second release
- **WHEN** one change was archived before `v0.1.0` and one after it, and the script runs with `--dry-run` alone
- **THEN** it names version 0.1.0, the tag `v0.1.0` and only the later change, and exits 0

### Requirement: A release is one commit, one tag and one changelog section
The script SHALL put the notes, unchanged, into `CHANGELOG.md` under a heading with the version and the date, above the older releases, and create the file if there is none. It SHALL commit this with the version files as `chore(release): v<version>`, with a short body that points to the changelog, and put an annotated tag `v<version>` on that commit.

#### Scenario: The changelog of two releases
- **WHEN** 0.1.0 and then 0.2.0 have been released
- **THEN** `CHANGELOG.md` has its title, then the section of 0.2.0, then that of 0.1.0, each with its date and its own notes as they were in the file

#### Scenario: The commit and the tag
- **WHEN** a release has been prepared
- **THEN** one commit `chore(release): v<version>` is added that touches nothing but `CHANGELOG.md`, `pyproject.toml` and `uv.lock`, and its message does not hold the notes
- **AND** `v<version>` is an annotated tag on that commit, and the working tree is clean

### Requirement: A dry run changes nothing and shows everything
With `--dry-run` the script SHALL change no file, commit, tag or remote. Given the options of a release, it SHALL print the changelog section and the commands that the release will run.

#### Scenario: Dry run of a release
- **WHEN** the script runs with `--dry-run` and valid options, for a first or a later release
- **THEN** files, commits, tags and `origin` are as before
- **AND** the section it printed is the one that the release then writes

### Requirement: A failed release can be finished or undone
When a step fails after the first change, the script SHALL stop and exit non-zero, leave what the failing command printed readable, and print two things: the commands that finish the release once the cause is fixed, and the ones that undo it.

#### Scenario: A hook refuses the commit
- **WHEN** a git hook makes the release commit fail
- **THEN** the hook's output is shown, there is no new commit or tag, and both sets of commands are printed
- **AND** once the hook passes, running the first set gives the same commit and tag as an undisturbed release

#### Scenario: The release is undone
- **WHEN** the release commit failed, of a first or a later release, and the second set of commands is run
- **THEN** files, commits and tags are as before the release
