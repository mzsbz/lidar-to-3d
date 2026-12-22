# Tasks

Baseline at `d3e86ed`: `sh scripts/project.sh gates` is fully green, 5 passed, nothing skipped. There are no known failures.

## 1. A toolchain path without Blender

- [x] 1.1 In `flake.nix`, build the dev shell from one function that takes extra packages: `default` gets Blender, `ci` gets none. Say in a comment why Blender is separate, and correct the comment that says Blender runs on the CPU in CI. `git add` the file so Nix sees it.
  Verify: `for s in default ci; do nix path-info --derivation -r .#devShells.x86_64-linux.$s > /tmp/$s.drvs && grep -ci blender /tmp/$s.drvs; done` prints a count above 0 for `default` and 0 for `ci`, with both lists non-empty.
- [x] 1.2 In `scripts/project.sh`, accept `--ci` as the second argument of `setup` and `gates`, read before the `nix develop` step: it selects the `ci` shell and adds `-m "not blender and not gpu"` to the one pytest line. Refuse any other second argument. Update the header comment and the usage line. Register the markers `blender` and `gpu` in `pyproject.toml`, and mark no test yet.
  Verify: `sh scripts/project.sh gates --cii; echo $?` prints the usage and 2, and `sh scripts/project.sh setup --ci` exits 0.
- [x] 1.3 Watch unmarked tests fail on the CI path. Commit nothing in this task; record the output.
  Verify: `env -u IN_NIX_SHELL CUDA_VISIBLE_DEVICES=-1 sh scripts/project.sh gates --ci` exits non-zero with 3 failed, 2 passed: both Blender tests with `FileNotFoundError: 'blender'`, the Open3D one because CUDA is not available.

## 2. Mark the tests and switch CI over

- [ ] 2.1 Mark `tests/test_blender.py` with `blender`. In `tests/test_gpu.py`, replace the `skipif` with the module marker `gpu`, add `blender` to the bake test, drop the unused import, and correct the docstring, which says the tests are skipped in CI.
  Verify: `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0 with 2 passed, 3 deselected. With one marker temporarily misspelled, `nix develop --command uv run pytest` stops with an error naming it.
- [ ] 2.2 Check that the local gates fail, and do not skip, when something is missing or broken. Take each planted fault out again.
  Verify: `CUDA_VISIBLE_DEVICES=-1 sh scripts/project.sh gates` exits non-zero with both GPU tests failed and none skipped. With an `assert False` planted in the script `tests/test_blender.py` runs, `sh scripts/project.sh gates` fails and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` passes.
- [ ] 2.3 In `.github/workflows/ci.yml`, call `setup --ci` and `gates --ci`. Correct the comments that list Blender among the tools and say CI and a local push run the same checks. Delete the `FILL IN` note about an end-to-end step: such a step would need Blender.
  Verify: `grep -n -E "project.sh|Blender|FILL IN" .github/workflows/ci.yml` shows both calls with `--ci`, no claim that CI has Blender, and no `FILL IN`.

## 3. Correct what the documents say

- [ ] 3.1 In the `CLAUDE.md` playbook: the first row says `gates` matches the pre-push hook and that CI runs the same without the tests marked `blender` or `gpu`; the Blender and GPU rows name the marker to use, forbid skipping by looking at the machine, and say CI's green covers neither; the `flake.nix` row adds `setup --ci`, `gates --ci` and the closure check from task 1.1. In `scripts/README.md`, the `project.sh` row mentions `--ci`.
  Verify: `git grep -n -i -E "same as the pre-push hook and CI|skips these tests|as in CI" -- CLAUDE.md scripts tests flake.nix .github` finds no statement that is now false.
- [ ] 3.2 Edit the Purpose of `openspec/specs/infra-ci-workflows/spec.md` directly, since a delta cannot change it: the heavy job is the project's install, lint, type check and the tests that need neither Blender nor a GPU, and the local gates are where the rest run. Leave the requirements to the archive step.
  Verify: `node scripts/check-spec-purpose.mjs` and `openspec validate infra-ci-workflows --type spec` pass.

## 4. Whole-change check

- [ ] 4.1 Run the complete local gates on this machine, with its RTX 4080, after everything above is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with 5 passed and no test skipped or deselected.

## Workflow follow-up

- On the pull request, read the `build-test` log: it should end with 2 passed, 3 deselected, and contain no line that fetches or builds Blender.
