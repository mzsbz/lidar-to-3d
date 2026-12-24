Tracking issue for change `prepare-release`.

## Summary

The project cannot cut a release yet. `scripts/release.mjs` checks that everything is merged and clean, but the steps after that are placeholders: the version, the notes, the commit and the tag. After this change, `/release` prepares a release, the user reads the notes in full, and nothing is published without their yes. The change itself releases nothing.

## Problem

- `scripts/release.mjs` stops with "TODO: implement project release steps".
- The version stands in `pyproject.toml` and in `uv.lock`, and both have to agree.
- The rules always ask for a higher version. The first release should be the 0.1.0 that is already there.
- There is no `CHANGELOG.md` and no release page on GitHub.
- `.claude/commands/release.md` still has a part marked `FILL IN`.
- The planned push of the commit and its tag is not one operation: if GitHub refuses the commit, the tag is published anyway.

## Proposal

Decided by the user on 2026-12-24:

- The first release is 0.1.0. The number goes up from the release after that.
- The notes are a short text in plain words for people who use the tool: what is new and what the known problems are. They are not a list of internal changes. The user reads them before anything is published.
- The notes go into `CHANGELOG.md` and onto a GitHub release page.
- Nothing is pushed or published without a yes from the user for that release.

How it works:

- The script sets the version with uv, puts the reviewed notes into `CHANGELOG.md`, commits and tags. A dry run shows all of it and changes nothing.
- It stops before its first change when there are no notes, or when the version, the lock file, the changelog and the tags here and on GitHub do not fit together.
- If it fails half way, it prints the commands that finish the release and the ones that undo it.
- It asks nothing and never pushes. `/release` does the publishing: the commit and the tag together or not at all, then the release page.
- While the version starts with 0, new abilities or changed behaviour raise the middle number and pure fixes the last one. The user picks.

## Consequences

- Tests run the real script in a small repository of their own, with a local folder in place of GitHub. They cannot reach this repository, GitHub or the network. They run in the local checks and in CI.
- `/release` and the release page are not covered by tests. The first real use is 0.1.0, with the user approving each step.
- The script needs a connection to GitHub, also for a dry run.
- A release that was prepared but not published blocks the next one until it is published or removed.
- No packages, installers or other files are attached. GitHub adds the source archive itself.
