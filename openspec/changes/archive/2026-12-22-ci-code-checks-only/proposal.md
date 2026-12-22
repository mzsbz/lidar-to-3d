# Proposal

Tracking issue: #1

## Why

CI enters the same dev shell as a developer machine, so every pull request downloads and unpacks Blender (a 385 MB archive that no binary cache holds). CI needs it for one test; the two GPU tests are skipped there. CI should check the code; the tests that need Blender or a GPU belong on the developer's machine, which has both.

## What Changes

- CI runs lint, the format check, the type check, and the tests that need neither Blender nor a GPU. It never downloads or builds Blender.
- Local checks stay complete. The pre-push hook and `sh scripts/project.sh gates` keep running every test.
- `scripts/project.sh` gains one option, `--ci`, for `setup` and `gates`. It selects a dev shell without Blender and leaves out the marked tests. The commands themselves stay defined once.
- A test that needs Blender or a GPU says so with a marker. An unmarked one fails in CI, because what it needs is not there.
- The GPU tests no longer skip themselves when they find no NVIDIA GPU. **BREAKING** for a machine without one: its local gates, and so its pushes, now fail instead of passing with skipped tests.
- The specs, the playbook and the comments that say CI and a local push run the same checks are corrected.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `infra-ci-workflows`: CI runs the code checks only, no longer everything a local push runs. Adds that CI does not fetch Blender, that local gates run every test, and how a test is kept out of CI. The accepted gaps in CI coverage become three.

## Impact

- Toolchain: `flake.nix` (a second dev shell), `scripts/project.sh`, `.github/workflows/ci.yml`, `pyproject.toml` (two markers).
- Tests: `tests/test_blender.py`, `tests/test_gpu.py`. No code under `src/` changes.
- Docs: `CLAUDE.md` playbook, `scripts/README.md`, the Purpose of `infra-ci-workflows`.
- A green CI run no longer says anything about Blender. The local gates are the only check of it.
- Open3D (about 400 MB) is still downloaded in CI, because pyright reads its type stubs. This is accepted.
- The synced harness files `.githooks/pre-push` and `.github/workflows/rails.yml` are not touched.
