# Tasks

Heavy commands (setup, gates) run one at a time, through the lock if the parent names one.

## 1. Take the rebuild out of main

- [ ] 1.1 Check that the branch `rebuild` is on GitHub with everything that leaves `main`. If not, stop and report. Verify: after `git fetch origin rebuild`, `git diff --name-only --diff-filter=D b115aa6 FETCH_HEAD -- rebuild tests openspec .claude/agents` prints nothing, and `curl -sI` on the picture and on both links to the branch's documents in `design.md` answers 200
- [ ] 1.2 Remove with `git rm` every file added since `5fca64c`, except `openspec/changes/rebuild-to-own-branch/` and the live specs `openspec/specs/rebuild-*`, which go in the archive step. Then delete the ignored caches left in the emptied folders with `git clean -fdX -- rebuild tests/small_house`. Verify: `git diff --cached --name-only --diff-filter=A 5fca64c` lists only those two, and `ls rebuild` finds nothing
- [ ] 1.3 Restore the edited files: `git checkout 5fca64c -- CLAUDE.md flake.nix openspec/config.yaml pyproject.toml scripts/project.sh tests/test_vocabularies.py uv.lock`. Verify: `git diff --cached --stat 5fca64c -- CLAUDE.md flake.nix openspec/config.yaml pyproject.toml scripts/project.sh tests/test_vocabularies.py uv.lock src` prints nothing
- [ ] 1.4 Put the texts from `design.md` into `README.md`, `docs/HANDOFF.md` and `docs/CLOSED.md`, and leave `.raise.json` as it is. Verify: `git diff 5fca64c -- README.md docs/HANDOFF.md docs/CLOSED.md .raise.json` shows only these texts, the sentence "Work on the program itself stopped" and the area `rebuild`
- [ ] 1.5 Install the smaller set of dependencies and check that Blender is still kept out of CI. Verify: `sh scripts/project.sh setup --ci` and then `sh scripts/project.sh setup` pass; `nix path-info --derivation -r .#devShells.x86_64-linux.ci | grep -ci blender` prints 0, and the same for `default` prints more than 0
- [ ] 1.6 Commit and compare the whole tree. Verify: `git diff --stat=200 5fca64c HEAD` lists only `README.md`, `docs/HANDOFF.md`, `docs/CLOSED.md`, `.raise.json`, `openspec/changes/rebuild-to-own-branch/` and, until the archive step, `openspec/specs/` (the nine `rebuild-*`, `infra-ci-workflows`, `meta-change-lifecycle`); `git grep -liE 'rebuild|modeller'` names no file outside that list

## Workflow follow-up

- Archive step: delete the nine folders `openspec/specs/rebuild-*` and the two requirements. Then `git diff --stat=200 5fca64c HEAD` lists only the four files and `openspec/changes/archive/<date>-rebuild-to-own-branch/`.
- The full gates run once, in the pre-push hook when the pull request is opened. The gates with `--ci` run on GitHub.
- After the merge, the parent merges this commit into `rebuild` with `git merge -s ours`, as that branch's HANDOFF says.
