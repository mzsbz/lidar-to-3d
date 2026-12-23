# Tasks

Baseline at `cb03c21`: `sh scripts/project.sh gates` is fully green, 543 passed in 35 s. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. Each group ends with lint, types and tests green. "Design" is `design.md` in this folder; the rules are in `docs/arcs/open/scan-to-model/design-meshing.md`. A test that needs a surface uses scenes of at most 60,000 points.

## 1. The detail and the option

- [x] 1.1 Test in `tests/test_ingest.py` that the working cloud records its detail (design 1): 0.018232475, 1/3 and 1e-17 come back exactly; `detail` raises with the file's name when the comment is missing, is a word, or is 0, negative, `nan` or `inf`; `write` refuses such a number with `ValueError`; the exact header; `ingest.run` records 0.03125 for a side of 125 m, 0.05 for `--detail 0.05`, and the same for a coarse scan; the colour cloud's header is unchanged. Give `scene.working_cloud` a detail.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py` fails on the new cases.
- [x] 1.2 Write and read the detail in `ingest.py`.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py tests/test_thinning.py` passes.
- [x] 1.3 Test the option in `tests/test_cli.py` and `tests/test_pipeline.py`: 1,000,000 without it, 200000 and 100 reach `meshing.run` through the pipeline; 99, 0, -1, `1.5` and `x` exit 2, name the value and leave no trace; the help has the default and says that a surface with fewer triangles stays as it is. Change the fakes to the signature `meshing.run(cloud, triangles, work)`.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` fails on the new cases.
- [x] 1.4 Add `meshing.check_triangles`, the parameter in `pipeline.py`, the option in `cli.py`, and the signature of the stub.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` passes, and so does `nix develop --command pyright`.
- [x] 1.5 Move `_three_digits` and `_points` from `ingest.py` to `messages.py` as `three_digits` and `points`, with their tests.
  Verify: `nix develop --command uv run pytest` passes, and `git grep -n "_three_digits\|def _points" -- src` finds nothing.

## 2. One process that can be ended

- [x] 2.1 Test `workers.alone` in `tests/test_workers.py` with functions in `tests/worker_tasks.py` (design 2): the result comes back; it runs in another process; a `LidarTo3dError` arrives as it is and a `ZeroDivisionError` as such; what the function prints reaches the terminal, and what it writes to file descriptors 1 and 2 with `os.write` does not; SIGKILL and `MemoryError` give the error about memory; `os.abort` gives an error with the signal and what was written to descriptor 2 before. With a script in a process group of its own, whose child is inside one long native call that keeps Python's lock (Open3D's Poisson on a ball of 200,000 points, started right before): Ctrl-C to the group once and three times, and at ten moments from the start of the process on, gives no traceback and an empty group within 2 s; SIGKILL to the command leaves the group empty within 2 s. The same for the pool when the command is killed while a task holds the lock.
  Verify: `nix develop --command uv run pytest tests/test_workers.py` fails because `workers.alone` does not exist and because the pool's process outlives the command.
- [x] 2.2 Write `alone`, and replace the thread in `_end_with_the_command` by the kernel's signal for both.
  Verify: this passes ten times in a row: `nix develop --command sh -c 'for i in 1 2 3 4 5 6 7 8 9 10; do uv run pytest -q tests/test_workers.py tests/test_interrupts.py || exit 1; done'`.

## 3. Which side is outside

- [x] 3.1 Write `tests/test_facing.py` with scenes whose normals follow from their construction, each normal given with a random sign (design 8). All of these are right on at least 99 % of the points: a level floor, a ball, a town of ground, two houses with gable roofs, a free-standing wall 12 measures thick and a ball above the ground, and small level squares of 6 to 20 measures floating above a floor. A facade alone, at 0, 30 and 70 degrees, has one side on every point and is reported as not clear; the town is not. A closed box inside another one gets one side throughout. One point, two points and points on a line do not fail. Turning all input signs round changes nothing.
  Verify: `nix develop --command uv run pytest tests/test_facing.py` fails because `lidar_to_3d.facing` does not exist.
- [x] 3.2 Write `facing.py`.
  Verify: `nix develop --command uv run pytest tests/test_facing.py` passes. Then, one at a time and undone again, leave out the tie-break, the smoothing, and the second look at hidden points: each makes a test fail.

## 4. From the cloud to the mesh

- [x] 4.1 Add the scenes for meshing to `tests/shapes.py`: a floor with round holes and with squares floating above it, with sizes given in measures (design 3), level or tilted, on a grid or at random, thinned with a detail so that the spacing is 0.9, 1, 1.2, 1.5, 2 and 3 times the detail. In `tests/test_meshing.py`, first test the measure itself: a level grid with a point every metre has a spacing of 1.023 m, worked out by hand from its sixth neighbour, so the measure is that at a detail of 0.5 m and exactly the detail at 2 m; a dense tilted plane gives exactly the detail; a second call gives the same number to the last digit; 1 to 6 points do not fail. Then test the scenes, at every one of these ratios, by casting rays through known places (design 12): holes of 6 and 9 measures are covered completely and holes of 12 and 20 are open; squares with a diagonal of 6 measures are gone and those of 14 are there; two balls 3,000 measures apart are both there; nothing inside the opening of 20 measures is further than two measures from a point, with distances computed by comparing all pairs. The same holds at 0.001 and 1000 times the size, and on a dense scene with twice the detail for holes and squares twice as large. Beside a dense part, a part with points 1.5 measures apart is covered.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` fails with `StageNotBuiltError`.
- [x] 4.2 In the same file, test the number of triangles: a ball to 1,000 gives 950 to 1,000; a surface with fewer than wanted is not simplified; the floor simplified to a tenth keeps its closed and open holes, its rim moves by less than two measures, and no piece is below ten measures; a target that cannot be reached is said. Test two runs on one scene: the same openings and pieces, numbers of triangles within 1 %, and 99 % of each surface within a tenth of a measure of the other. Test the sides: ground up, houses and balls outward, a facade one way with the message.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` fails on the new cases.
- [x] 4.3 In the same file, test what is said and refused (design 3, 9 and 11): the exact output for a scene with one closed gap and one removed piece, with areas worked out by hand to 10 %; nothing on standard error and no "WARNING"; a wall with a point every 10 cm and a detail of 0.75 mm comes out whole, and the run names 0.102 m and the limit of 1.02 m; a scene at a ratio of 1.2 does not mention the spacing; clouds of 1, 2, 3 and 10 points and one whose pieces are all too small give the message about size and no file, and when the spacing decides it names the distance between the points and no finer `--detail`; a scan longer than 16,000 measures names `--crop` and a detail that then works; too little free memory, with the amount replaced by the test, names both amounts and a detail that then fits, also on a scene whose spacing is three times its detail, where the detail named is coarser than the spacing; a full disk names the file. Every detail named in a message is accepted by `--detail`.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` fails on the new cases.
- [x] 4.4 Write the stage in `meshing.py` (design 2 to 7, 9 and 11).
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` passes. Then, one at a time and undone again: measure gaps at corners only, connect patches through corners, use a boundary weight of 1, leave out the second removal of pieces, use the detail alone as the measure, and use the spacing alone. Name in the report which test each one fails, and add a test for any that fails none.

## 5. The command on real input

- [ ] 5.1 Change `tests/test_cli.py` and `tests/test_pipeline.py` for the installed command: on the scene's scan it stops at texturing, without colours at export, each with exit 1, the message, and an empty folder; with `--keep-work` the folder holds `mesh.ply` next to the clouds, and the mesh covers the rectangle. Ctrl-C once and three times while the surface of a large ball is being built: exit 130 within 2 s, only "Interrupted", an empty folder and an empty process group. The command killed at that point leaves no process. Its child killed: exit 1 and the message about memory. Importing `lidar_to_3d.cli` still does not load Open3D.
  Verify: `nix develop --command uv run pytest tests/test_cli.py tests/test_pipeline.py` passes, and `nix develop --command uv run pytest -m "not blender and not gpu" --durations=15` takes less than 90 s in total.
- [ ] 5.2 Extend `tests/check_sample_scan.py` by meshing (design 12): it follows the output to tell the stages apart, checks each against its own limits, and loads the mesh with Open3D to check the triangles, the distances both ways, the area added, the limit of 0.183 m in the output, and what faces up. Correct its opening text and the exit it expects. Run it.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py /home/nixos/lidar-to-3d/data/boa_morte/raw/boa_morte.ply` exits 0, and exits 1 when its limit for meshing's memory is temporarily set to 2 GB. Quote its numbers in the report.
- [ ] 5.3 Render the mesh kept by `lidar-to-3d` on the church with headless Blender, with the back of the surface in red: the whole from two sides, a tower, a tree, and the roof from close by. Look at every picture for holes in the roof and spire, bulges, floating crumbs, torn rims and red where the front should be.
  Verify: `blender --background --factory-startup --python-exit-code 1 --python <script>` exits 0 and writes the pictures. Name each in the report with what it shows. The roof and the spire are closed, and apart from openings and trees no large area is red.
- [ ] 5.4 Use the command by hand as a user would, on the real scan in a terminal: `--triangles 100000`, `--crop` to a tower (`14 -3 -36 22 5 -20`) alone and with `--detail 0.0005`, `--detail 0.05`, `--detail 0.005`, and Ctrl-C during each line that meshing prints. Read every message and fix any that does not say what to do. Both runs on the tower say that the points decide, with limits of about 7 cm. Keep memory below 13 GB.
  Verify: quote the output in the report with the time from each Ctrl-C to the prompt, none above 2 s. The output folder is empty after each run without `--keep-work`, and `pgrep -f multiprocessing.spawn` finds nothing.

## 6. The project's records

- [ ] 6.1 Add a dated entry to `docs/arcs/open/scan-to-model/design-meshing.md` with the points of design 13, in the style of the entries in `design-ingest.md`, and with the numbers measured in 5.2. The measure for coarse scans and the refusal when memory is too small are recorded as decisions of the user on 2026-12-23. In `design-ingest.md`, add that `--detail` alone does not help against a stray point more than 16,000 times the measure away, only `--crop` does.
  Verify: `git diff cb03c21 -- docs/arcs/open/scan-to-model/design-meshing.md docs/arcs/open/scan-to-model/design-ingest.md` only adds lines, and names every point of design 13.
- [ ] 6.2 In `arc.md`, tick meshing, name the texturing sitting as the next step, and replace the known problem under Meshing by what was measured and what stays open: thin crosses and wires, walls thinner than about 8 measures, parts of a scan more than about twice as sparse as the rest, and scans made indoors. Leave `map.md` and `docs/HANDOFF.md` alone.
  Verify: `node scripts/check-arc-status.mjs` passes, and `git diff --stat cb03c21 -- docs` lists only `arc.md`, `design-ingest.md` and `design-meshing.md`.
- [ ] 6.3 With the `openspec` skill, add a rule for designs to `openspec/config.yaml`: Open3D's native calls keep Python from running, so nothing else in the process reacts, Ctrl-C included, and they print warnings directly to the terminal. Code under `src/` runs one that can take longer than a second through `workers.alone`.
  Verify: `openspec instructions design --change mesh-surface --json` shows the rule, and `git diff cb03c21 -- openspec/config.yaml` shows only it.

## 7. Whole-change check

- [ ] 7.1 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped or deselected, and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, leaving out only tests marked `blender` or `gpu`.

## Workflow follow-up

- `docs/HANDOFF.md` still names meshing's sitting as the next step. The parent session updates it when the change lands.
