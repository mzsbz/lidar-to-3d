# Tasks

## 1. The dependency, the option and the mesh

- [ ] 1.1 Add `xatlas` to the dependencies in `pyproject.toml` with a comment on what it is for, and lock it.
  Verify: `nix develop --command uv lock`, then `sh scripts/project.sh setup` and `sh scripts/project.sh gates` pass. In both shells, `nix develop .#default --command uv run python -c "import xatlas; xatlas.Atlas()"` and the same with `.#ci` exit 0.
- [ ] 1.2 Test the option in `tests/test_cli.py` and `tests/test_pipeline.py`: 8192 without it; 512, 4096 and 16384 reach `texturing.run` through the pipeline; 511, 16385, 0, -1, `1.5` and `x` exit 2, name the value and leave no trace; the help has the default, the smallest and the largest size; without colours the option changes nothing. Change the fakes to the signature `texturing.run(mesh, colours, size, work)`.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` fails on the new cases.
- [ ] 1.3 Add `texturing.check_size`, the parameter in `pipeline.py`, the option in `cli.py`, and the signature of the stub.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` passes, and so does `nix develop --command pyright`.
- [ ] 1.4 Test `Mesh.read` in `tests/test_meshing.py` (design 1): it gives back what `Mesh.write` got, to the last digit and in order; it raises a `LidarTo3dError` with the file's name for a file cut short by one byte, a file with a byte too many, a file that is not a PLY, a PLY of another layout, and a triangle that names a vertex that does not exist.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` fails because `Mesh.read` does not exist.
- [ ] 1.5 Write `Mesh.read`.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` passes.

## 2. Processes with a time limit

- [ ] 2.1 Test `workers.alone_within` in `tests/test_workers.py` (design 5): a result within the limit comes back; a function inside a long native call (`compute_without_end` in `tests/worker_tasks.py`) is ended after a limit of 2 s, with `TookTooLongError` within 1 s more and no process left; Ctrl-C before the limit works as in `alone`.
  Verify: `nix develop --command uv run pytest tests/test_workers.py` fails because `alone_within` does not exist.
- [ ] 2.2 Write it, with `alone` as the case without a limit.
  Verify: this passes five times in a row: `nix develop --command sh -c 'for i in 1 2 3 4 5; do uv run pytest -q tests/test_workers.py tests/test_interrupts.py || exit 1; done'`.
- [ ] 2.3 Test `run_script` in `tests/test_blender.py` (design 9), with a command in a process group of its own that runs a script inside a native call without end: Ctrl-C to the group ends both within 2 s without a traceback; SIGKILL to the command alone leaves the group empty within 2 s; a limit of 5 s gives a `BlenderError` that names the script and the limit, and leaves no process; Blender killed by SIGKILL gives the message about memory; `/proc/self/oom_score_adj` is 1000 in the script. The tests that exist, arguments included, stay as they are.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` fails on the killed command, the limit, the message and the score.
- [ ] 2.4 Change `blender.py`.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` passes.

## 3. Unwrapping

- [ ] 3.1 Write a helper for tests, `tests/flat.py`: it casts one ray per pixel at the triangles laid flat at their UVs, and returns for each pixel the triangle and the place on the surface (design, "Alternatives"). Also find the patches of a set of UVs: triangles belong together when they share an edge with equal UVs. Test it on two triangles whose pixels are worked out by hand.
  Verify: `nix develop --command uv run pytest tests/test_flat.py` passes, and fails when rows and columns are swapped in the helper.
- [ ] 3.2 Write `tests/test_unwrapping.py` for xatlas (design 3). Shapes: two triangles, a ball, a box, a rough floor of 100,000 triangles, a rough street of 1000 by 10. For each at 512 and 2048 px: every triangle has UVs from 0 to 1; no blending of four pixels at 100,000 random places meets another patch; the width of a pixel on the surface differs by less than a factor of 2 between the 5th and the 95th percentile. The ball at 0.001, 1 and 100 times its size fills at least 40 % each time. The street fills at least half. A ball with a triangle that names a corner twice, one with all corners in one place and one on a line: the three are reported as left out, the others are laid out. Only such triangles: the message about area. The limit is 60 s for 2 triangles and 300 s for a million.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` fails because `lidar_to_3d.unwrapping` does not exist.
- [ ] 3.3 Write `unwrapping.py` without the fallback.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` passes. Then, one at a time and undone again, leave out the scaling, the limit on patches and the removal of triangles without area, and set the padding to 0: each makes a test fail.
- [ ] 3.4 Test the fallback in the same file (design 4 and 5). In CI, with Blender's part replaced: a function that never returns in place of xatlas and a limit of 2 s, one that aborts, one that raises, and one that returns UVs that are not finite each lead to the fallback, with the line that names the reason; a bug (`ZeroDivisionError`) does not. Marked `blender`: the shapes of 3.2 meet the same demands, except the share of the street and the width of a pixel; the ball with the three bad triangles finishes within 30 s; 20,000 small separate triangles at 512 px, where a margin of 2 px does not fit, get UVs from 0 to 1 with an area. When the fallback fails too, the error names its reason.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` fails on the new cases.
- [ ] 3.5 Write the task `unwrap` in `src/lidar_to_3d/for_blender/texturing.py` and the choice between the methods. Make sure pyright accepts the file and the built package contains it.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` and `nix develop --command pyright` pass, and `nix develop --command sh -c 'uv build --wheel -o "$(mktemp -d)" 2>&1 && git grep -n "import bpy" -- src'` lists only that file. Name in the report how the wheel was checked to hold the script.

## 4. The position map

- [ ] 4.1 Write `tests/test_baking.py`, marked `blender` (design 6): the position map of the ball and of the rectangle of `tests/scene.py`, moved so that it has negative coordinates, agrees with `tests/flat.py` within a ten-thousandth of the shape's size, and covers the same pixels except at most 1 % at edges. At 512 px, at 5000 px (more than one tile, no multiple of 4096), and at 0.001 times the size. With `CUDA_VISIBLE_DEVICES` empty it works too. Marked `gpu` as well: the script says that it used the GPU, and when the bake on it raises, that it went on with the processor. In CI: a map that is empty, or that lacks a tenth of the pixels, is refused with the message; a full disk names the file.
  Verify: `nix develop --command uv run pytest tests/test_baking.py` fails because there is no task `bake`.
- [ ] 4.2 Write the task `bake` and the part of `texturing.py` that makes the file, runs it and checks the result.
  Verify: `nix develop --command uv run pytest tests/test_baking.py` passes, with `-m gpu` as well. Then bake one tile less, and swap rows and columns, one at a time and undone again: each makes a test fail.

## 5. The colours and the finished files

- [ ] 5.1 Write `tests/test_colouring.py` for CI, with the position map from `tests/flat.py` (design 7): on a ball with random colours, 99.9 % of the covered pixels have exactly the colour of the nearest point, found by comparing all pairs; a gap has the colours around it; a cloud of one point colours everything; points 100 pixels apart give areas of one colour; the pixel under a triangle that covers no pixel has its colour; blending at 100,000 places never gives a colour that is not between those of its own patch; pixels far from patches have the average colour; no pixel is black unless a point is.
  Verify: `nix develop --command uv run pytest tests/test_colouring.py` fails because `lidar_to_3d.colouring` does not exist.
- [ ] 5.2 In the same file, test the files: the image is square, has the size asked for at 512 and 700, 8 bits and three channels; the OBJ has the triangles of the mesh in order and gives its positions back to the last digit; the three triangles without area are there and have the UV of a neighbour; the MTL and image are named by relative path; a full disk for the image and the OBJ gives a message with the file's name, also for an image so small that Open3D's writer reports success.
  Verify: `nix develop --command uv run pytest tests/test_colouring.py` fails on the new cases.
- [ ] 5.3 Write `colouring.py`.
  Verify: `nix develop --command uv run pytest tests/test_colouring.py` passes. Then leave out the turning of the rows, the spreading, and the pixels for small triangles, one at a time and undone again: each makes a test fail.
- [ ] 5.4 Change `tests/test_texturing.py`: `texturing.run` on the rectangle gives a textured mesh that Blender reads with the right colour at the middle of each quarter, the same positions and the size asked for. Once in CI with rays in place of the bake and Open3D as the reader, once marked `blender` with everything real. Test the exact output (design 10), that nothing else is printed, that the size of a pixel is right on a square metre worked out by hand, the remark when patches are less than a pixel apart, and that the working folder holds only the textured mesh afterwards, also after a failure in each step.
  Verify: `nix develop --command uv run pytest tests/test_texturing.py` fails with `StageNotBuiltError`.
- [ ] 5.5 Write `texturing.run`.
  Verify: `nix develop --command uv run pytest tests/test_texturing.py` and `nix develop --command pyright` pass.

## 6. The command on real input

- [ ] 6.1 Change `tests/test_cli.py` and `tests/test_pipeline.py`: the installed command stops at export with and without colours, exit 1, the message, an empty folder; with `--keep-work` the folder holds the textured mesh next to the mesh and the clouds, and nothing else. The case with colours runs Blender, so mark it. Without Blender on the path it exits 1 and says where Blender comes from; this one runs in CI. Ctrl-C once and three times during xatlas, the bake at 8192 px and the colouring: exit 130 within 2 s, only "Interrupted", an empty folder, an empty process group. The command killed at each of these points leaves no process. The colouring's process killed: exit 1 and the message about memory. Importing `lidar_to_3d.cli` loads neither Open3D nor xatlas.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` passes, and `nix develop --command uv run pytest -m "not blender and not gpu" --durations=15` takes less than 150 s in total.
- [ ] 6.2 Extend `tests/check_sample_scan.py` by texturing with the limits of design 12, all from the finished files and `tests/flat.py`. The command now stops at export. Correct the opening text, the disk space and the memory it names. Run it.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py /home/nixos/lidar-to-3d/data/boa_morte/raw/boa_morte.ply` exits 0, and exits 1 when the image is turned upside down before the check. Quote its numbers in the report.
- [ ] 6.3 Render the textured mesh kept by `lidar-to-3d` on the church with headless Blender, importing the OBJ and showing the image as it is, without light: the whole from two sides, the clock, the roof from close by, a tree, and a place where a gap was closed. Render the same roof with the fallback, by making xatlas fail. Look at every picture for black or grey spots, lines along the edges of patches, turned or shifted colours, and specks.
  Verify: `blender --background --factory-startup --python-exit-code 1 --python <script>` exits 0 and writes the pictures. Name each in the report with what it shows. No seam and no black or misplaced area is seen, and the fallback's picture shows the same roof, less sharp.
- [ ] 6.4 Use the command by hand as a user would, in a terminal, with `--keep-work`: on the whole scan with `--texture-size 16384` and with `512`; cropped to a tower (`14 -3 -36 22 5 -20`); with `--triangles 100` and `--triangles 3000000`; and Ctrl-C during each line that texturing prints. Read every message and fix any that does not say what to do. One heavy run at a time.
  Verify: quote in the report the output, the time and the peak memory of texturing in each run, none above 13 GB, and the time from each Ctrl-C to the prompt, none above 2 s. `pgrep -fa "blender|multiprocessing.spawn"` finds nothing afterwards.

## 7. The project's records

- [ ] 7.1 Add a dated entry to `docs/arcs/open/scan-to-model/design-texturing.md` with every point of design 13, in the style of the entries in `design-meshing.md`, with the numbers measured in 6.2 to 6.4 where they differ from the plan's. Say of each number whether it comes from the plan's trial or from the finished code.
  Verify: `git diff 5535722 -- docs/arcs/open/scan-to-model/design-texturing.md` only adds lines, and names every point of design 13.
- [ ] 7.2 In `arc.md`, tick texturing, name the sitting for export as the next step, and replace the known problem under Texturing by what was measured and what stays open: smooth flat strips, the fallback on long scans, and that points further apart than a pixel show as spots. Leave `map.md` and `docs/HANDOFF.md` alone.
  Verify: `node scripts/check-arc-status.mjs` passes, and `git diff --stat 5535722 -- docs` lists only `arc.md` and `design-texturing.md`.
- [ ] 7.3 With the `openspec` skill, correct `openspec/config.yaml`: xatlas unwraps the mesh, and Blender bakes, unwraps when xatlas fails, and exports. The term "bake" becomes: recording for every pixel of the image, through the mesh's UVs, which place of the surface it covers; the scan's colours are put on the pixels from that. The rule on Open3D's native calls names xatlas as well.
  Verify: `openspec instructions design --change texture-surface --json` shows the new text, and `git diff 5535722 -- openspec/config.yaml` shows only these three changes.

## 8. Whole-change check

- [ ] 8.1 Run the full local gates and the CI variant after everything is committed. The baseline is 726 tests, all green.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped or deselected, and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, leaving out only tests marked `blender` or `gpu`.

## Workflow follow-up

- `docs/HANDOFF.md` still names texturing's sitting as the next step. The parent session updates it when the change lands.
- In `map.md`, the table of regions lists `nearest.py` under meshing. Texturing uses it too, so it belongs to the spine. `unwrapping.py`, `colouring.py` and `for_blender/texturing.py` belong to texturing. No boundary changes. The parent session updates the table when the change lands.
