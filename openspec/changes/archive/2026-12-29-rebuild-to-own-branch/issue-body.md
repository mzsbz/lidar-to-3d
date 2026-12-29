Tracking issue for change `rebuild-to-own-branch`.

## Summary

The church rebuilt by an agent moves out of `main` to its own branch, [`rebuild`](https://github.com/mzsbz/lidar-to-3d/tree/rebuild). `main` is again only the program that turns a scan into a model, and its README points to the experiment.

## Problem

The rebuild is a finished experiment about one building and no feature of the program. Still it is most of what `main` holds: about 87,000 lines in 350 files, extra packages, a browser in the dev shell, and rules for agents that only the rebuild needs.

## Proposal

- Put the files on `main` back to the state before the experiment (commit `5fca64c`). The program's own code has not changed since then.
- Add a short section to the README with one picture, the credit for the scan and a link to the branch.
- Say in the project's status documents that the rebuild is finished and where its record is.
- Keep the label `rebuild` for issues, because its open problems stay in this repository.

## Consequences

- The program does not change, and no release is due.
- Setup and checks on `main` get lighter.
- History is not rewritten: the old commits stay on `main`.
- Links to the rebuild's files on `main` stop working. The same paths work on the branch.
- An ordinary merge of `main` into `rebuild` would delete the rebuild there. That branch's `docs/HANDOFF.md` says how to merge.
