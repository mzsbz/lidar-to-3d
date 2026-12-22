# Design

## Context

See `proposal.md` for why. What shapes the approach:

- `scripts/project.sh` re-enters itself through `nix develop` before it does anything, so `setup` as well as `gates` realises whatever the shell contains. Both need to pick the shell.
- `.githooks/pre-push` is a synced harness file that calls `sh scripts/project.sh gates` with no option. The complete run therefore has to be the default, and CI has to be the one that asks for less.
- `tests/test_gpu.py` skips itself when `nvidia-smi` is not on the PATH. That was there for CI, but it also skips silently on a developer machine whose driver is broken.

The approach below was tried in a scratch copy of the repository. The numbers quoted come from that trial.

## Goals / Non-Goals

**Goals:**
- One place that defines the lint, type and test commands.
- Forgetting anything (the marker, the option) gives a failure or a more complete run, never a silent gap.

**Non-Goals:**
- Making the Open3D download smaller, or caching anything in CI.
- Running Blender or GPU tests on a self-hosted runner.
- Rehearsing CI exactly on a developer machine: a local `--ci` run still sees the GPU.

## Decisions

### A `--ci` option, not an environment variable

`setup` and `gates` take an optional second argument, `--ci`. The script reads it before the `nix develop` step, enters `.#ci` instead of `.#default`, and passes its arguments on unchanged. Any other second argument prints the usage and exits 2.

Reading GitHub's `CI=true` instead would need no change in `ci.yml`, but other tools and sandboxes set it too, and then the hook would quietly run fewer tests. A separate `gates-ci` command would repeat the list of checks, which is how the two drift apart.

### Two dev shells from one definition

`flake.nix` gets a function that builds the shell from a list of extra packages. `default` passes Blender, `ci` passes nothing. Python, uv, ruff, pyright, the library path and the uv settings are written once. Nix is lazy, so entering `ci` does not even evaluate `nix/blender.nix`.

### Two markers, and leaving out by marker only

`pyproject.toml` registers `blender` and `gpu`. With `--ci`, the one pytest line in `gates` gets `-m "not blender and not gpu"`; without it, it gets nothing. ruff and pyright have no variant.

- `tests/test_blender.py`: `blender`.
- `tests/test_gpu.py`: `gpu` for the module, in place of the `skipif`, and `blender` as well on the bake test.

An unmarked test cannot slip through. CI has no `blender` command and no GPU, so the test runs there and fails: in the trial, the unmarked tests gave `FileNotFoundError: 'blender'` and a failed `cuda.is_available()`. `--strict-markers` is already on, so a misspelled marker is an error. Marking a test by mistake only costs its run in CI; it still runs locally.

Alternatives: a `conftest.py` that skips by looking at the machine is the silent skip this change removes. Naming files in the CI command (`pytest tests/test_ingest.py`) would leave out every new test file unnoticed. A single `local` marker would work but does not say what a test needs.

### A missing GPU fails the local gates

Removing the `skipif` means a machine without a usable NVIDIA GPU cannot pass `gates`, and so cannot push through the hook. That is the literal reading of "a test must never be silently skipped on a developer machine", and the only machine in use has the GPU.

### Proving it before the pull request

Blender is already in this machine's Nix store, so a run that works proves nothing about downloads. The proof is the closure: `nix path-info --derivation -r .#devShells.x86_64-linux.ci` lists everything the shell could be built from or fetch. In the trial it named Blender 0 times for `ci` and 2 times for `default` (the package and its archive). The `default` listing is the control: it shows that the search would find Blender.

The scenarios here are about the toolchain, so commands prove them, not new pytest tests. A test about CI would itself have to call Nix.

| Scenario | Proof |
| --- | --- |
| CI runs the code checks | tasks 2.2 and 2.3 |
| The option is misspelled | task 1.2 |
| The CI environment is inspected | task 1.1 |
| A new test forgets its marker | task 1.3, before any test is marked |
| A marker is misspelled | task 2.1 |
| Gates on a machine with Blender and a GPU | task 4.1 |
| Gates where no GPU is usable; a change breaks a Blender script | task 2.2 |
| `main` moved since the last run | unchanged GitHub behaviour, carried over from the current spec |

## Risks / Trade-offs

- [A Blender regression passes CI when someone pushes with `--no-verify` or without the hook] → Accepted and written into the spec as the third gap. `change.mjs pr` runs the same checks itself when the repository's hook is not armed.
- [`gates --ci` run from inside the default dev shell still finds Blender, because the script does not re-enter when `IN_NIX_SHELL` is set] → It only affects a local rehearsal. CI starts outside any shell, and the tasks run the check with `env -u IN_NIX_SHELL`.
- [Someone adds Blender to the shared part of the shell] → A comment in `flake.nix` says why it is separate, and the playbook row for `flake.nix` carries the closure check.
