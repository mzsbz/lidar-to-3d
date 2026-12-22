# Tasks

Baseline at `a841356`: `sh scripts/project.sh gates` is fully green, 149 passed in 13 s. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. Each group ends with lint, types and tests green. "Design" is `design.md` in this folder; the rules are in `docs/arcs/open/scan-to-model/design-ingest.md`.

## 1. The boundaries after amendment 1

- [x] 1.1 Test the model's files (design 10). In `tests/test_vocabularies.py`, pin `ModelFormat` as glb, fbx, obj. In `tests/test_export.py`: `.fbx` in any case, `.stl` refused with all three extensions named, `files` and `offset_file` for every combination of format, texture and `move_to_origin`, main file last, `check()` naming a missing or empty offset file, and the exact content of the offset file. Extend `scene.model` by format, texture and offset file. Nothing in CI can write an FBX, so there it is a few bytes that only stand in for one; say so in its comment.
  Verify: `nix develop --command uv run pytest tests/test_export.py tests/test_vocabularies.py` fails on the missing `FBX` and `offset_file`.
- [x] 1.2 Change `ModelFormat`, `Model` and the signature of the stub `export.run`.
  Verify: `nix develop --command uv run pytest tests/test_export.py tests/test_vocabularies.py` passes, and `git grep -n "offset.json" -- src` finds one line of code besides help and comments.
- [x] 1.3 Test the run in `tests/test_pipeline.py`: what ingest and export now receive, including the shift read from the working cloud; without a colour cloud texturing does not run, the message says so, and export gets the mesh; the finished files for each format, with and without colours and option; the names refused before the run, and `church.offset.json` left alone for a GLB or FBX without the option. In `tests/test_cli.py`: `--detail` and `--move-to-origin` reach the pipeline; a detail of 0, -1, `nan`, `inf` or `x` exits 2 and names the value; the help explains the option for each format; `.stl` replaces `.fbx` as the unknown extension.
  Verify: `nix develop --command uv run pytest tests/test_pipeline.py tests/test_cli.py` fails on the new cases.
- [x] 1.4 Change `pipeline.py`, `cli.py` and the signature of the stub `ingest.run`, and add `ingest.check_detail`. The command's description no longer promises a texture.
  Verify: `nix develop --command uv run pytest tests/test_pipeline.py tests/test_cli.py` passes, and so does `nix develop --command pyright`.

## 2. Failures the skeleton left open

- [ ] 2.1 Test in `tests/test_pipeline.py` and `tests/test_cli.py` a working folder that the system refuses to delete, by taking the write permission from the output folder once the model is placed: the message has the folder and the reason, the model stays, "The model is ready" is printed, exit 0. The same after a failed stage: both messages, exit 1. No traceback in either.
  Verify: `nix develop --command uv run pytest tests/test_pipeline.py tests/test_cli.py` fails with `PermissionError` in the new tests.
- [ ] 2.2 Handle it in `_working_folder` (design 11).
  Verify: `nix develop --command uv run pytest tests/test_pipeline.py tests/test_cli.py` passes.
- [ ] 2.3 Test in `tests/test_ingest.py` and `tests/test_meshing.py` that writing a cloud or a mesh to a full disk gives an error with the file and "No space left on device", through a link to `/dev/full` at the file's name; and that a cloud with a position of 1e300 or `nan` is refused and not written.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py tests/test_meshing.py` fails on the new cases.
- [ ] 2.4 Write arrays with `file.write` instead of `tofile` in `ingest.py` and `meshing.py`, turn the error into a `LidarTo3dError`, and check the positions (design 8, last paragraph).
  Verify: `nix develop --command uv run pytest tests/test_ingest.py tests/test_meshing.py` passes, and `git grep -n tofile -- src` finds nothing.

## 3. Reading the scan in pieces

- [ ] 3.1 Test the header in `tests/test_ingest.py`: `check_scan` accepts every number type under both of its names, colours in 8 and 16 bits, and no colours. It refuses each case under "Points that cannot be used" and "Colours that cannot be used" in the spec `pipeline-command`, an unknown type and a property listed twice, each with its own message.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py` fails on the new cases.
- [ ] 3.2 Move the header to `ply.py` with the encoding and the types, and extend `check_scan` (design 4).
  Verify: `nix develop --command uv run pytest tests/test_ingest.py` passes.
- [ ] 3.3 Write `tests/test_ply.py`, each case with one piece and with pieces of about 200 bytes. The same points come back from all three encodings, with extra properties before, between and after the wanted ones, with faces after the points, with Windows line ends, tabs and double spaces, and with no line end at the very end. Refused with the text the spec `pipeline-ingest` asks for: too few points in each encoding, an empty line, a word, too few and too many values, a short line directly followed by a long one, a `#`, and the colours 300, -1 and 12.5. `nan` and `inf` are read. A damaged line in the last piece is reported with its number in the file.
  Verify: `nix develop --command uv run pytest tests/test_ply.py` fails because `lidar_to_3d.ply` cannot read points yet.
- [ ] 3.4 Write the reading in `ply.py` (design 2 steps 1 and 2, and design 3).
  Verify: `nix develop --command uv run pytest tests/test_ply.py` passes.

## 4. Running in processes

- [ ] 4.1 Write `tests/test_workers.py` with functions from a small module of its own: results come in the order of the tasks; one task runs in the test's own process; an error in a task arrives as it is and the first one in order wins; a process that ends itself gives a `LidarTo3dError` that mentions memory, within 10 s. With a script started in its own process group: Ctrl-C sent to the group at ten moments from 0.1 to 1 s, and twice in a row, gives no traceback from a process and leaves the group empty. Killing the script with SIGKILL leaves the group empty within 5 s. In `tests/test_cli.py`: importing `lidar_to_3d.cli` in a fresh Python does not load `open3d`.
  Verify: `nix develop --command uv run pytest tests/test_workers.py tests/test_cli.py` fails because `lidar_to_3d.workers` does not exist and `open3d` is loaded.
- [ ] 4.2 Write `workers.py` (design 8) and import Open3D in `ingest.py` only when a cloud is read.
  Verify: this passes ten times in a row: `nix develop --command sh -c 'for i in 1 2 3 4 5 6 7 8 9 10; do uv run pytest -q tests/test_workers.py tests/test_cli.py || exit 1; done'`.

## 5. From points to clouds

- [ ] 5.1 Write `tests/test_thinning.py`, first the reference of design 12: a loop with `Fraction` and a dictionary. Then compare `ingest.run` with it on random points: near zero, at survey coordinates, with many points per cube, with 16-bit colours, without colours, cropped, and with `--detail`. Each case runs once in one piece and once with small pieces and buckets, in processes. Compare as sets of points: positions to one step of single precision, colours exactly.
  Verify: `nix develop --command uv run pytest tests/test_thinning.py` fails with `StageNotBuiltError`, and tests of the reference itself against cubes worked out by hand pass.
- [ ] 5.2 In `tests/test_ingest.py`, test the remaining scenarios of the spec `pipeline-ingest`: the shift of both examples, the detail of 73 m, a coarse scan kept whole, all points in one place, a point on the face of the box, an empty box with the extent in the message, some and only invalid points, a detail that is too fine, what is printed in a terminal and to a file, a full disk while thinning, a scan that gives a read error, and a working folder with nothing but the clouds afterwards. Replace the test that ingest is not built.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py` fails with `StageNotBuiltError` in the new cases.
- [ ] 5.3 Write `ingest.run` (design 2, 5, 6, 7 and 9).
  Verify: `nix develop --command uv run pytest tests/test_thinning.py tests/test_ingest.py` passes. Then, one at a time and undone again, sum positions in single precision, drop the last piece, and round colours down: each makes a test fail.

## 6. The command on real input

- [ ] 6.1 Change `tests/test_cli.py` for the installed command: on the scene's scan it exits 1 with the meshing message and leaves the folder empty, and with `--keep-work` it leaves both clouds. Add Ctrl-C during ingest with small pieces: exit 130, "Interrupted", no traceback, an empty folder and an empty process group.
  Verify: `nix develop --command uv run pytest tests/test_cli.py` passes, and `nix develop --command uv run pytest -m "not blender and not gpu" --durations=10` takes less than 40 s in total.
- [ ] 6.2 Write `tests/check_sample_scan.py` (design 13), with the C program's counts 14,159,086 and 34,556,009 and where they come from in a comment. Run it on the real scan, which is only read. Give the measured time, memory and counts in the report.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py /home/nixos/lidar-to-3d/data/boa_morte/raw/boa_morte.ply` exits 0, and exits 1 when its memory limit is temporarily set to 1 GB.
- [ ] 6.3 Use the command by hand as a user would, on the church: a plain run, `--crop` to a tower, a box beside the church, `--detail 0.05`, `--detail 0.00001`, Ctrl-C while it thins, and the first 100 MB of the file as a scan of its own. Look at the progress in a terminal, read every message, and fix any that does not say what to do. Render one kept colour cloud with Open3D and look at it: the church, upright, in its colours.
  Verify: quote the output of all seven in the report. `ls -A` on the output folder is empty after each run without `--keep-work`, and `pgrep -f multiprocessing.spawn` finds nothing.

## 7. The project's records

- [ ] 7.1 With the `openspec` skill, edit `openspec/config.yaml`. The rule on Open3D readers (#6) says that they do not raise on a damaged file: they return an empty result or, for a binary file that ends early, the full number of points with arbitrary values in place of the missing ones, so code under `src/` that calls one checks that the file is complete and the result is not empty, and raises. The first line names OBJ, FBX and glTF. "Model" is the finished result, textured or, for a scan without colours, plain grey, exported as OBJ, FBX or glTF. Name FBX in the description in `pyproject.toml` too.
  Verify: `openspec instructions design --change ingest-scan --json` shows the new rule and terms, and `git diff a841356 -- openspec/config.yaml pyproject.toml` shows only these lines.
- [ ] 7.2 In `docs/arcs/open/scan-to-model/arc.md`, tick ingest, make the meshing sitting the next step, and replace the known problem under Ingest with what 6.2 measured. In `design-ingest.md`, add a dated entry: building ingest added two refusals the rules did not name, a `--detail` below a millionth of the longest side and a list among the properties of a point, with the reasons from design 4 and 5; and the measured memory confirms the limit of 6 GB. Leave `map.md` and `docs/HANDOFF.md` alone.
  Verify: `node scripts/check-arc-status.mjs` passes, and `git diff --stat a841356 -- docs` lists only `arc.md` and `design-ingest.md`.

## 8. Whole-change check

- [ ] 8.1 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped or deselected, and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, leaving out only tests marked `blender` or `gpu`.

## Workflow follow-up

- `docs/HANDOFF.md` still says that no stage is built and that ingest is next. The parent session updates it when the change lands.
- #6 is solved by 7.1. The parent session closes it after the merge.
