# Proposal

Tracking issue: #31

## Why

The project cannot cut a release yet. `scripts/release.mjs` checks that everything is merged and clean, but the steps after that are placeholders that stop with an error. The user wants to publish 0.1.0 soon and settled the rules for it on 2026-12-24.

This change builds the machinery only. It releases nothing, creates no tag in this repository, and does not write the notes of 0.1.0. It belongs to no arc.

## What Changes

Decided by the user:

- **The first release is the 0.1.0 already in `pyproject.toml`.** The number goes up from the release after that.
- **The notes are a short text in plain words for people who use the tool:** what is new and what the known problems are, not a list of internal changes. The user reads them in full before anything is published.
- **They go into `CHANGELOG.md` and onto a GitHub release page.**
- **Nothing is pushed or published without a yes from the user for that release.**

What follows from it:

- `scripts/release.mjs` reports what was archived since the last release, sets the version in `pyproject.toml` and `uv.lock`, puts the notes into `CHANGELOG.md`, commits and tags. A dry run shows all of it and changes nothing.
- It stops before its first change when the version, the lock file, the changelog or the tags do not fit together, or when there are no notes. The checks of the git state stay as they are.
- When it fails half way, it prints the commands that finish the release and the ones that undo it.
- **BREAKING** for the script's options: `--notes-file` replaces `--summary` and `--summary-file`. The script asks nothing and never pushes any more, so `--no-push` goes too. No release was ever made with them.
- `/release` writes the notes with the user, and after a yes pushes the commit with its tag and creates the release page.
- `README.md` says where releases are found.

Not included: attached files, packages or installers, and a `--version` option for the command.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `release-workflow`: what the script does to the repository becomes part of it. Reviewed notes replace the one-sentence summary, the first release has no bump, and the release page is published after the push.

## Impact

- `scripts/release.mjs`, `.claude/commands/release.md` and the `release-workflow` spec
- New: `tests/test_release.py`. The tests need Node, which every push and CI already have.
- `README.md`, `scripts/README.md`, a comment in `.github/workflows/ci.yml`, and `arc.md` of `scan-to-model`
- `CHANGELOG.md` appears with the first release, not with this change.
