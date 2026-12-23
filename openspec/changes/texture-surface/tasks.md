# Tasks

## 1. The dependency, the option and the mesh

- [x] 1.1 Add `xatlas` to the dependencies in `pyproject.toml` with a comment on what it is for, and lock it.
  Verify: `nix develop --command uv lock`, then `sh scripts/project.sh setup` and `sh scripts/project.sh gates` pass. In both shells, `nix develop .#default --command uv run python -c "import xatlas; xatlas.Atlas()"` and the same with `.#ci` exit 0.
- [x] 1.2 Test the option in `tests/test_cli.py` and `tests/test_pipeline.py`: 8192 without it; 512, 4096 and 16384 reach `texturing.run` through the pipeline; 511, 16385, 0, -1, `1.5` and `x` exit 2, name the value and leave no trace; the help has the default, the smallest and the largest size; without colours the option changes nothing. Change the fakes to the signature `texturing.run(mesh, colours, size, work)`.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` fails on the new cases.
- [x] 1.3 Add `texturing.check_size`, the parameter in `pipeline.py`, the option in `cli.py`, and the signature of the stub.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` passes, and so does `nix develop --command pyright`.
- [x] 1.4 Test `Mesh.read` in `tests/test_meshing.py` (design 1): it gives back what `Mesh.write` got, to the last digit and in order; it raises a `LidarTo3dError` with the file's name for a file cut short by one byte, a file with a byte too many, a file that is not a PLY, a PLY of another layout, and a triangle that names a vertex that does not exist.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` fails because `Mesh.read` does not exist.
- [x] 1.5 Write `Mesh.read`.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` passes.
- [x] 1.6 Name the project's licence, which the user chose on 2026-12-23: `license = "AGPL-3.0-only"` under `[project]` in `pyproject.toml`. The file `LICENSE` comes to main in a pull request of its own.
  Verify: `nix develop --command sh -c 'd=$(mktemp -d) && uv build --wheel -o "$d" && python -c "import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); print(z.read(next(n for n in z.namelist() if n.endswith(\"METADATA\"))).decode())" "$d"/*.whl'` prints `License-Expression: AGPL-3.0-only`, and `nix develop --command uv lock --check` passes.

## 2. Processes with a time limit

- [x] 2.1 Test `workers.alone_within` in `tests/test_workers.py` (design 5): a result within the limit comes back; a function inside a long native call (`compute_without_end` in `tests/worker_tasks.py`) is ended after a limit of 2 s, with `TookTooLongError` within 1 s more and no process left; Ctrl-C before the limit works as in `alone`.
  Verify: `nix develop --command uv run pytest tests/test_workers.py` fails because `alone_within` does not exist.
- [x] 2.2 Write it, with `alone` as the case without a limit.
  Verify: this passes five times in a row: `nix develop --command sh -c 'for i in 1 2 3 4 5; do uv run pytest -q tests/test_workers.py tests/test_interrupts.py || exit 1; done'`.
- [x] 2.3 Test `run_script` in `tests/test_blender.py` (design 9), with a command in a process group of its own that runs a script inside a native call without end: Ctrl-C to the group ends both within 2 s without a traceback; SIGKILL to the command alone leaves the group empty within 2 s; a limit of 5 s gives a `BlenderError` that names the script and the limit, and leaves no process; Blender killed by SIGKILL gives the message about memory; `/proc/self/oom_score_adj` is 1000 in the script. The tests that exist, arguments included, stay as they are.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` fails on the killed command, the limit, the message and the score.
- [x] 2.4 Change `blender.py`.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` passes.

## 3. Unwrapping

- [x] 3.1 Write a helper for tests, `tests/flat.py` (design 12): a plain rasteriser in NumPy that returns for each pixel, in double precision, whether a triangle covers its middle and the position on the surface. It uses neither Open3D nor anything from `src/`. Also find the patches of a set of UVs: triangles belong together when they share an edge with equal UVs. Test it on two triangles in an image of 8 x 8 whose pixels and positions are worked out by hand.
  Verify: `nix develop --command uv run pytest tests/test_flat.py` passes, and fails when rows and columns are swapped in the helper. `grep -n "open3d\|lidar_to_3d" tests/flat.py` finds nothing.
- [x] 3.2 Write `tests/test_unwrapping.py` for xatlas (design 3). Generated meshes: two triangles, a ball, a box, a rough floor of 100,000 triangles, a rough street of 1000 by 10. For each at 512 and 2048 px: every triangle has UVs from 0 to 1; no blending of four pixels at 100,000 random places meets another patch; the width of a pixel on the surface differs by less than a factor of 2 between the 5th and the 95th percentile. The ball at 0.001, 1 and 100 times its size fills at least 40 % each time. The street fills at least 40 %. A ball with a triangle that names a corner twice, one with all corners in one place and one on a line: the three are reported as left out, the others are laid out. Only such triangles: the message about area. The limit is 60 s for 2 triangles and 300 s for a million.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` fails because `lidar_to_3d.unwrapping` does not exist.
- [x] 3.3 Write `unwrapping.py` without the fallback.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` passes. Then, one at a time and undone again, leave out the scaling, the limit on patches and the removal of triangles without area, and set the padding to 0: each makes a test fail.
- [x] 3.4 Test the fallback in the same file (design 4 and 5). In CI, with Blender's part replaced: a function that never returns in place of xatlas and a limit of 2 s, one that aborts, one that raises, and one that returns UVs that are not finite each lead to the fallback, with the line that names the reason; a bug (`ZeroDivisionError`) does not. Marked `blender`: the shapes of 3.2 meet the same demands, except the share of the street and the width of a pixel; the ball with the three bad triangles finishes within 30 s; 20,000 small separate triangles at 512 px, where a margin of 2 px does not fit, get UVs from 0 to 1 with an area. When the fallback fails too, the error names its reason.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` fails on the new cases.
- [x] 3.5 Write the script `src/lidar_to_3d/for_blender/unwrap.py` and the choice between the methods. Make sure pyright accepts the file and the built package contains it.
  Verify: `nix develop --command uv run pytest tests/test_unwrapping.py` and `nix develop --command pyright` pass, and `grep -rn --include="*.py" "import bpy" src` lists only that file. `nix develop --command sh -c 'd=$(mktemp -d) && uv build --wheel -o "$d" && python -m zipfile -l "$d"/*.whl'` lists the script.

## 4. The places of the pixels

- [x] 4.1 Write `tests/test_places.py` (design 6). In CI, against numbers worked out by hand for the rectangle of `tests/scene.py` in an image of 8 x 8, and against `tests/flat.py` for a ball, a box and a rough floor at 512 and 700 px, moved so that some coordinates are negative, and for the ball at 0.001 and 100 times its size: the same pixels are covered, except at most 0.1 % at edges, and positions agree within a hundred-thousandth of the shape's size. Rows asked for in bands of 256, 100 and 1 give the same as all at once. A band no triangle covers is empty and no error. One test marked `blender`: a real bake of the ball at 512 px, by a script that belongs to the test, gives positions within a ten-thousandth of its size, on the same pixels except at most 1 % at edges.
  Verify: `nix develop --command uv run pytest tests/test_places.py` fails because `lidar_to_3d.places` does not exist.
- [x] 4.2 Write `places.py`, and move what keeps Open3D quiet from `meshing.py` to a shared function in the spine.
  Verify: `nix develop --command uv run pytest tests/test_places.py tests/test_meshing.py` passes. Then swap rows and columns, cast at the corners of the pixels instead of their middles, and start each band one row late, one at a time and undone again: each makes a test in CI fail.

## 5. The colours and the finished files

- [x] 5.1 Write `tests/test_colouring.py` for CI, with the places from `tests/flat.py` as the expected ones (design 7): on a ball with random colours, 99.9 % of the covered pixels have exactly the colour of the nearest point, found by comparing all pairs; a gap has the colours around it; a cloud of one point colours everything; points 100 pixels apart give areas of one colour; the pixel under a triangle that covers no pixel has its colour; blending at 100,000 places never gives a colour that is not between those of its own patch; pixels far from patches have the average colour; no pixel is black unless a point is.
  Verify: `nix develop --command uv run pytest tests/test_colouring.py` fails because `lidar_to_3d.colouring` does not exist.
- [x] 5.2 In the same file, test the files: the image is square, has the size asked for at 512 and 700, 8 bits and three channels; the OBJ has the triangles of the mesh in order and gives its positions back to the last digit; the three triangles without area are there and have the UV of a neighbour; the MTL and image are named by relative path; a full disk for the image and the OBJ gives a message with the file's name, also for an image so small that Open3D's writer reports success.
  Verify: `nix develop --command uv run pytest tests/test_colouring.py` fails on the new cases.
- [x] 5.3 Write `colouring.py`.
  Verify: `nix develop --command uv run pytest tests/test_colouring.py` passes. Then leave out the turning of the rows, the spreading, and the pixels for small triangles, one at a time and undone again: each makes a test fail.
- [x] 5.4 Change `tests/test_texturing.py`: `texturing.run` on the rectangle gives a textured mesh that Blender reads with the right colour at the middle of each quarter, the same positions and the size asked for. Once in CI with Open3D as the reader and no Blender on the path, once marked `blender` with Blender as the reader. Test the exact output (design 10), that nothing else is printed, that the size of a pixel is right on a square metre worked out by hand, the remark when patches can be less than two pixels apart, and that the working folder holds only the textured mesh afterwards, also after a failure in each step.
  Verify: `nix develop --command uv run pytest tests/test_texturing.py` fails with `StageNotBuiltError`.
- [x] 5.5 Write `texturing.run`.
  Verify: `nix develop --command uv run pytest tests/test_texturing.py` and `nix develop --command pyright` pass.

## 9. Points without a colour

Added on 2026-12-23, after a real street showed them (design 14). Done before group 6.

- [x] 9.1 Test it in `tests/test_ingest.py` and `tests/test_thinning.py`. A fine cube with a black and a coloured point has the colour and the position of the coloured one; a fine cube with only black points has no point in the colour cloud; the working cloud is the same whatever the colours are, and the black points count in it. The exact reference in `test_thinning.py` gets a case with a third of the points black, in 8 and in 16 bits. The 16-bit colour 1 0 0 is a colour, although it is 0 0 0 in 8 bits, and so is the 8-bit colour 0 0 1. A scan whose used points are all black, also when only the part inside the crop box is, gives no colour cloud and says why. From one point in a thousand on, the run says how many points have no colour, below that nothing. In `tests/test_cli.py`, the installed command on an all-black scan skips texturing.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py tests/test_thinning.py tests/test_cli.py` fails on the new cases.
- [x] 9.2 Leave the points out of the colour cloud in `ingest.py`.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py tests/test_thinning.py tests/test_cli.py` passes, and `nix develop --command pyright` too.
- [x] 9.3 Record it: a dated entry in `docs/arcs/open/scan-to-model/design-ingest.md`, the point in the entry of `design-texturing.md` with the numbers of the street, and the decision in `arc.md` under 2026-12-23.
  Verify: `git diff 7ae5d4f -- docs/arcs/open/scan-to-model` shows the three, and `node scripts/check-arc-status.mjs` passes.

## 6. The command on real input

- [x] 6.1 Change `tests/test_cli.py` and `tests/test_pipeline.py`: the installed command stops at export with and without colours, exit 1, the message, an empty folder; with `--keep-work` the folder holds the textured mesh next to the mesh and the clouds, and nothing else. All of this runs in CI, so without Blender. With xatlas made to fail there, it exits 1 and says where Blender comes from. Ctrl-C once and three times during xatlas and while the pixels are coloured at 8192 px: exit 130 within 2 s, only "Interrupted", an empty folder, an empty process group. The command killed at each of these points leaves no process. The colouring's process killed: exit 1 and the message about memory. The same for Ctrl-C and the killed command during the fallback, marked `blender`. Importing `lidar_to_3d.cli` loads neither Open3D nor xatlas.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` passes, and `nix develop --command uv run pytest -m "not blender and not gpu" --durations=15` takes less than 180 s in total.
- [x] 6.2 Write `tests/test_unusual_scans.py` for CI (design 7). It makes two point clouds with colours and runs the installed command on them with `--keep-work` and `--texture-size 2048`. The street: 1000 by 10 m, about 1 million points, rough, with kerbs and boxes 1.5 m high, its red, green and blue telling the place along and across. The small object: a dented ball 6 mm wide with a point every 0.05 mm, its three channels telling on which side of the middle a place lies along X, Y and Z. In the kept textured mesh, for both: the triangles are those of the kept mesh, every corner has UVs from 0 to 1, at least 40 % of the image is covered, and at the middle of 99.9 % of the triangles, away from the borders between colours, the image shows the colour the scan has there. The expected colour comes from the formula that made the scan, not from the colour cloud. The surface has the area of the shape within 10 %. The run mentions no fallback.
  Verify: `nix develop --command uv run pytest tests/test_unusual_scans.py` passes three times in a row. Then leave out the scaling and the limit on patches in `unwrapping.py`, one at a time and undone again: the first makes the small object fail, the second the street. Quote the shares of the image in the report.
- [x] 6.3 Extend `tests/check_sample_scan.py` by texturing with the limits and the way to check them of design 12, from the finished files and without `places.py`. The command now stops at export. Correct the opening text, the disk space and the memory it names. Run it.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py <data of the main checkout>/boa_morte/raw/boa_morte.ply` exits 0, and exits 1 when the image is turned upside down before the check. Quote its numbers in the report.
- [x] 6.4 Render the textured mesh kept by `lidar-to-3d` on the church with headless Blender, importing the OBJ and showing the image as it is, without light: the whole from two sides, the clock, the roof from close by, a tree, and a place where a gap was closed. Render the street and the small object of 6.2 too. Render the same roof with the fallback, by making xatlas fail. Look at every picture for black or grey spots, lines along the edges of patches, turned or shifted colours, and specks.
  Verify: `blender --background --factory-startup --python-exit-code 1 --python <script>` exits 0 and writes the pictures. Name each in the report with what it shows. No seam and no black or misplaced area is seen, and the fallback's picture shows the same roof, less sharp.
- [x] 6.5 Use the command by hand as a user would, in a terminal, with `--keep-work`: on the whole scan with `--texture-size 16384` and with `512`; cropped to a tower (`14 -3 -36 22 5 -20`); with `--triangles 100` and `--triangles 3000000`; and Ctrl-C during each line that texturing prints. Read every message and fix any that does not say what to do. One heavy run at a time.
  Verify: quote in the report the output, the time and the peak memory of texturing in each run, none above 10 GB, and the time from each Ctrl-C to the prompt, none above 2 s. `pgrep -fa "blender|multiprocessing.spawn"` finds nothing afterwards.

## 7. The project's records

- [x] 7.1 Add a dated entry to `docs/arcs/open/scan-to-model/design-texturing.md` with every point of design 13, in the style of the entries in `design-meshing.md`, with the numbers measured in 6.2 to 6.5 where they differ from the plan's. The document already holds the choice of xatlas, when to look at it again, and the comparison of rays and bake: do not repeat them. Say of each number whether it comes from the plan's trial or from the finished code, and of each shape whether it is a generated mesh, a generated point cloud or a real scan.
  Verify: `git diff 7ae5d4f -- docs/arcs/open/scan-to-model/design-texturing.md` only adds lines, and names every point of design 13.
- [x] 7.2 In `arc.md`, tick texturing, name the sitting for export as the next step, and replace the known problem under Texturing by what was measured and what stays open: smooth flat strips, the fallback on long scans, and that points further apart than a pixel show as spots. Leave `map.md` and `docs/HANDOFF.md` alone.
  Verify: `node scripts/check-arc-status.mjs` passes, and `git diff --stat 7ae5d4f -- docs` lists only `arc.md`, `design-ingest.md` and `design-texturing.md`.
- [x] 7.3 With the `openspec` skill, correct `openspec/config.yaml`: Open3D does the meshing and the texturing, xatlas unwraps the mesh, and Blender exports and unwraps when xatlas fails. The term "bake" goes, because nothing bakes any more. In its place comes "position map: which place of the surface each pixel of the image covers, found through the mesh's UVs. The scan's colours are put on the pixels from it". The rule on Open3D's native calls names xatlas as well. The file says nothing about CUDA, and CUDA support, `tests/test_gpu.py` and the marker `gpu` stay as they are.
  Verify: `openspec instructions design --change texture-surface --json` shows the new text, `git diff 7ae5d4f -- openspec/config.yaml` shows only these changes, and `git diff --stat 7ae5d4f -- nix flake.nix tests/test_gpu.py` is empty.

## 8. Whole-change check

- [x] 8.1 Run the full local gates and the CI variant after everything is committed. The baseline is 726 tests, all green.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped or deselected, and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, leaving out only tests marked `blender` or `gpu`.

## Workflow follow-up

- `docs/HANDOFF.md` still names texturing's sitting as the next step. The parent session updates it when the change lands.
- In `map.md`, the table of regions lists `nearest.py` under meshing. Texturing uses it too, so it belongs to the spine. `unwrapping.py`, `places.py`, `colouring.py` and `for_blender/unwrap.py` belong to texturing. No boundary changes. The parent session updates the table when the change lands.
- `map.md` also names "bake" among the terms defined in `openspec/config.yaml`. The term is now "position map".
