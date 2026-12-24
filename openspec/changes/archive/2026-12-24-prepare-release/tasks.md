# Tasks

Baseline at `0ed28a8`: `sh scripts/project.sh gates` is fully green, 1165 passed in 5 minutes 18 seconds. With `--ci`, 1116 of these tests are selected. There are no known failures.

No task runs `scripts/release.mjs` without `--dry-run` in this repository, creates a tag here, or pushes one.

## 1. The script

- [x] 1.1 Write `tests/test_release.py` as decision 8 of `design.md` says: each test runs its own copy of the script in a throw-away repository with a local bare `origin`, and every process gets the short environment. Cover each scenario of these requirements in the spec delta: the script that asks nothing (run with no input), a prepared release that is not pushed, the version, what stops a release, the report, commit, tag and changelog, the dry run, and a failed release. For every refusal and dry run, compare the commit, tags, files and `origin` before and after. Publish the first release in the test with the push command the script printed. For the failed release, use a pre-commit hook that refuses, and run the printed commands: the ones to finish, and the ones to undo, for a first and for a later release. Accept the date from before or after the run, so that midnight breaks nothing. Add one test that each of the five git-state checks still refuses; those pass from the start.
  Verify: `nix develop --command uv run pytest tests/test_release.py` fails in every test that needs a new step or option, because of the placeholders or an unknown option, and passes only where the git-state checks refuse. Record which.
- [x] 1.2 Check that the tests cannot reach this repository, also when git hands them its own variables, before any code can create a tag.
  Verify: with `refs() { git for-each-ref; git rev-parse HEAD; git status --porcelain; }`, the output of `refs` is the same before and after `GIT_DIR="$(git rev-parse --absolute-git-dir)" nix develop --command uv run pytest tests/test_release.py`. Repeat it after 1.3, when the tests do create tags.
- [x] 1.3 In `scripts/release.mjs`, replace the four placeholders by decisions 1 to 6. Take out the prompts, the push, `--no-push`, `--summary` and `--summary-file`, and add `--notes-file`. Leave the five git-state checks as they are. Correct the header comment and the usage line.
  Verify: `nix develop --command uv run pytest tests/test_release.py` passes, the check of 1.2 holds again, `grep -n -E "TODO|readline|no-push|summary" scripts/release.mjs` finds nothing, and `git diff main -- scripts/release.mjs` shows no change inside the functions of the git-state checks.
- [x] 1.4 Check the tests where CI runs them, and that a missing Node fails them. In `.github/workflows/ci.yml`, the comment on `setup-node` says that the tests of the release script need Node as well.
  Verify: `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, and its count of passed tests is higher than the baseline by the number of tests in `tests/test_release.py`. With a `PATH` that has no `node`, those tests fail and none is skipped.

## 2. The command and the documents

- [x] 2.1 Rewrite `.claude/commands/release.md` to the spec delta and decision 7, with the sections the spec names and no `FILL IN`. It runs the script as `nix develop --command node scripts/release.mjs`, fetches with `git fetch --tags origin main`, and reads the open issues with `gh issue list --state open`. Notes: plain words, headings from `###` down, full links only, nothing private. The push gets a limit of at least 15 minutes. The failure section covers a script that failed half way, a push that was refused (nothing is published; how to undo the local commit and tag, only after the user agrees), and a release page that failed (repeat only that step). For a "not now", it prints both commands and says that the notes can be taken from `CHANGELOG.md` later.
  Verify: `grep -n -E "FILL IN|summary|no-push|readline|Readline" .claude/commands/release.md` finds nothing. Read the file once against every scenario of the spec that names the command, and note the section that covers each. Every option of `git push` and `gh release create` in it appears in their help.
- [x] 2.2 Edit the Purpose of `openspec/specs/release-workflow/spec.md` directly, since a delta cannot change it: the spec defines how a release is made, from the checks through the version, the notes, the commit and the tag to the push and the release page, and that a person approves it before it is published. Leave the requirements to the archive step.
  Verify: `node scripts/check-spec-purpose.mjs` and `openspec validate release-workflow --type spec` pass, and the Purpose no longer says that something is filled in later or that prompts are kept from firing.
- [x] 2.3 In `scripts/README.md`, the row of `release.mjs` says what it does: git-state checks, then the version, `CHANGELOG.md`, commit and tag; it never pushes, runs in `nix develop`, and is driven by `/release`. In `README.md`, add one line on releases that is true before the first one too, such as: "Each release is published on the [releases page](https://github.com/mzsbz/lidar-to-3d/releases), with what is new and what the known problems are." Do not link `CHANGELOG.md`, which does not exist yet.
  Verify: `git diff main -- README.md scripts/README.md` shows only these two places, and `gh release list` run beside the new line contradicts nothing in it.
- [x] 2.4 Under "Where work stopped" in `docs/arcs/open/scan-to-model/arc.md`: the release script is ready, and next are #12, if it is easy, and release 0.1.0. The user opened the GLB files of the church and the raccoon on 2026-12-24 in the viewer they normally use and found them fine; which program it was, they did not say. So that point leaves both lists, and only the closing of the arc still waits for the user. The known problems keep the list of programs that were not tried. Leave `docs/HANDOFF.md` to the parent session.
  Verify: `node scripts/check-arc-status.mjs` passes, `grep -n "Prepare the release script\|How a GLB looks" docs/arcs/open/scan-to-model/arc.md` finds nothing, and `git diff --stat main -- docs` lists only `arc.md`.

## 3. Whole-change check

- [x] 3.1 After everything is committed, run the full gates and look at what the real repository would release.
  Verify: `sh scripts/project.sh gates` exits 0 with no new failure against the baseline, and `git tag` and `git ls-remote --tags origin` print nothing. `nix develop --command node scripts/release.mjs --dry-run` in this worktree stops at the first git-state check and names `prepare-release`, which is right while the change is open.
- [x] 3.2 Added on 2026-12-24, after the push was refused: `test_blender_past_its_limit_is_ended` gave Blender 5 s, and on that day Blender needed about 6 s to get into its calculation (#32). It failed on `main` too, so it stopped every push, a release included. It gets 15 s; what it checks stays the same.
  Verify: `nix develop --command uv run pytest tests/test_blender.py -k past_its_limit` failed in 11 of 11 runs before (5 of them in the archive step) and passes in 4 of 4 after.

## Workflow follow-up

- The parent session writes `docs/HANDOFF.md`: preparing the release script leaves "Next up".
- After the merge, `nix develop --command node scripts/release.mjs --dry-run` on `main` reports 0.1.0 as the first release, with all archived changes. This is safe at any time. Releasing is a separate step with the user.
