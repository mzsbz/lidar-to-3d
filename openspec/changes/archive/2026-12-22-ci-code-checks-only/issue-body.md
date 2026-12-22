Tracking issue for change `ci-code-checks-only`.

## Summary

Every pull request makes CI download Blender, a large program it needs for only one test. CI should check the code and nothing more: style, types, and the tests that need neither Blender nor a graphics card. A developer's machine keeps running every test before each push.

## Problem

CI enters the same development environment as a developer machine, and that environment contains Blender: a 385 MB archive from blender.org that no binary cache holds. The GPU tests are skipped in CI, because the runner has no GPU.

Those GPU tests skip themselves whenever they find no NVIDIA driver. On a developer machine with a broken driver they would be skipped too, without anyone noticing.

## Proposal

- `scripts/project.sh` gets a `--ci` option for `setup` and `gates`. It uses an environment without Blender and leaves out the tests marked `blender` or `gpu`. Lint, type and test commands stay defined once, for CI and local runs alike.
- Tests say what they need with a marker and no longer skip themselves. A new test that forgets its marker fails in CI, because neither Blender nor a GPU is there.
- The pre-push hook and `sh scripts/project.sh gates` still run everything.
- The spec, the playbook and the comments that say CI and a local push run the same checks are corrected.

## Consequences

- A green CI run no longer says anything about Blender, and as before nothing about the GPU. Only the local checks cover them.
- A machine without a usable NVIDIA GPU can no longer pass the local checks, and so cannot push through the hook.
- CI still downloads Open3D (about 400 MB), because the type checker needs it.
