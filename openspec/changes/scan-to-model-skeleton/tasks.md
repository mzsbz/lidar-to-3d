# Tasks

Baseline at `586cf34`: `sh scripts/project.sh gates` is fully green, 5 passed. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. Each group ends with lint, types and tests green.

## 1. One way to run Blender

- [ ] 1.1 Write `tests/test_blender.py` against `blender.run_script` (design 8). Unmarked, with a stand-in `blender` shell script in a temporary `PATH`: the exact command line, arguments with a space and a leading dash, output from both streams in the error, a missing `blender`. Marked `blender`: a script that raises, a script that does not exist, and arguments arriving unchanged.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` fails because `lidar_to_3d.blender` does not exist.
- [ ] 1.2 Add `LidarTo3dError`, `InputError` and `StageNotBuiltError` to `__init__.py`, and write `blender.py`.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` passes.
- [ ] 1.3 Move the existing probe in `tests/test_blender.py` and the bake in `tests/test_gpu.py` to `run_script`, as scripts written to `tmp_path`. Keep their markers.
  Verify: `nix develop --command uv run pytest tests/test_blender.py tests/test_gpu.py` passes, and `git grep -n "factory-startup" -- src tests` finds the flags only in `blender.py` and in the test of the command line.

## 2. The shared shapes

- [ ] 2.1 Write `tests/scene.py` (design 9) and `tests/test_ingest.py`, replacing the tests of `load_point_cloud`: both clouds round-trip with positions, 8-bit colours and a large shift. Writing refuses empty or mismatched arrays. Reading refuses a damaged file and one without a shift. `CropBox` refuses non-finite values and a minimum not below its maximum. `check_scan` refuses each case in `pipeline-command` and accepts the scene's ASCII scan.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py` fails on the missing names.
- [ ] 2.2 Rewrite `ingest.py`: `WorkingCloud`, `ColourCloud`, `CropBox`, `check_scan` and the stub `run`. Remove `load_point_cloud`.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py` passes, and `git grep -n load_point_cloud -- src tests` finds nothing.
- [ ] 2.3 Write `tests/test_meshing.py`, `tests/test_texturing.py` and `tests/test_export.py`: `Mesh.write` gives a file Open3D reads back with the same triangles, and refuses no triangles or an index out of range. `check()` on a textured mesh and a model names a missing or empty file. `Model.files` lists the companions first and the main file last, and `.GLB` counts as GLB. In `tests/test_vocabularies.py`, pin the members of `ModelFormat`.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py tests/test_texturing.py tests/test_export.py tests/test_vocabularies.py` fails on the missing modules.
- [ ] 2.4 Write `meshing.py`, `texturing.py` and `export.py`: shapes, `ModelFormat` and stub `run`s with the signatures in design 1.
  Verify: the command from 2.3 passes, and so does `nix develop --command pyright`.
- [ ] 2.5 Add tests marked `blender` that import the scene's mesh and textured mesh in Blender: positions and Z up unchanged, every triangle present, a UV on every corner, the image loaded with its real size.
  Verify: `nix develop --command uv run pytest -m blender` passes, and fails when the scene's OBJ is temporarily written with Y and Z swapped.

## 3. The run

- [ ] 3.1 Write `tests/test_pipeline.py` with the stages replaced by functions that write the scene's shapes: the order and what each stage receives; GLB and OBJ placed with all their files; every refusal in `pipeline-command`, each leaving the folder as it was. For a stage that fails, a Ctrl-C, an incomplete model and a rename that fails halfway: nothing at the output path, and the working folder gone, or kept with `keep_work`. With the real stubs: the message names ingest. Pin the members and order of `Stage` in `tests/test_vocabularies.py`.
  Verify: `nix develop --command uv run pytest tests/test_pipeline.py tests/test_vocabularies.py` fails because `lidar_to_3d.pipeline` does not exist.
- [ ] 3.2 Write `pipeline.py` (design 5 to 7).
  Verify: `nix develop --command uv run pytest tests/test_pipeline.py tests/test_vocabularies.py` passes.

## 4. The command

- [ ] 4.1 Write `tests/test_cli.py`: options reach the pipeline, including a box with negative numbers. Exit codes 0, 1, 2 and 130 with their messages and no traceback. A `BlenderError` shows the stage and Blender's output. One test starts the installed `lidar-to-3d` as a separate process on the scene's scan and expects exit 1, the ingest message and an untouched output folder.
  Verify: `nix develop --command uv run pytest tests/test_cli.py` fails because `lidar_to_3d.cli` does not exist.
- [ ] 4.2 Write `cli.py` and add `lidar-to-3d = "lidar_to_3d.cli:main"` under `[project.scripts]` in `pyproject.toml`.
  Verify: `sh scripts/project.sh setup` and `nix develop --command uv run pytest tests/test_cli.py` pass, and `nix develop --command uv run lidar-to-3d --help` explains every option.
- [ ] 4.3 Use the command by hand as a user would, on the sample scan in the main checkout and on bad input: a missing scan, `.fbx`, five crop values, a missing folder, an existing output. Read every message and fix any that does not say what to do.
  Verify: `nix develop --command uv run lidar-to-3d /home/nixos/lidar-to-3d/data/boa_morte/raw/boa_morte.ply -o <empty folder>/church.glb` ends within 5 seconds with exit 1 and the ingest message, and `ls -A` shows the folder is still empty. Quote all six messages in the report.

## 5. The arc's record

- [ ] 5.1 In `docs/arcs/open/scan-to-model/arc.md`: `status: filling`, tick the skeleton, and make the ingest design sitting the next step. Add to the known problems, under Ingest, the questions this design leaves to its sitting: a scan without colours, a box without points, and how the user learns of a shift. Leave `map.md` and `docs/HANDOFF.md` alone.
  Verify: `node scripts/check-arc-status.mjs` passes, and `git diff --stat 586cf34 -- docs` lists only `arc.md`.

## 6. Whole-change check

- [ ] 6.1 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped or deselected, and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, leaving out only tests marked `blender` or `gpu`.

## Workflow follow-up

- `docs/HANDOFF.md` lists the arc as `mapped` and the skeleton as next. The parent session updates it when the change lands.
