# Tasks

`<data>` is the folder `data/` of the main checkout. Its scans are only read. `<scratch>` is a folder outside the repository. Say of every number in the report what it was measured on. Run only one heavy program at a time.

## 1. One thread for small clouds

- [x] 1.1 Before any change to the code, run the finished command on stone tool 1 and the raccoon with `--keep-work`. Note the time of the whole command and of meshing alone, from the line `Running meshing` to the line of the next stage. In the kept `mesh.ply`, measure the share that shows its front from straight above with 400,000 rays, and from 48 directions above and 48 below with 20,000 rays each, as in the last entry of `design-meshing.md`.
  Verify: `nix develop --command uv run lidar-to-3d <data>/stone_tools/1.ply -o <scratch>/before/stone.glb --keep-work` and the same with `<data>/raccoon/raccoon.ply` exit 0. Quote both times and the shares; that entry has 100.00 % for all of them.
- [x] 1.2 In `src/lidar_to_3d/meshing.py`, add the constant `_ONE_THREAD_UP_TO` without using it yet. In `tests/test_meshing.py`, write the test of design 2: one thread at the limit, all of them (`-1`) with one point more.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py -k thread` fails because Open3D is given `-1` where 1 is expected, and for no other reason.
- [x] 1.3 Use the constant in `_poisson` and remove `_THREADS` (design 1). In `tests/test_meshing.py`, take the threads out of the fixture `here` and its docstring, and correct the two comments of design 4.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` passes, and `grep -rn "_THREADS\|timing of its threads" src tests` finds nothing.
- [x] 1.4 Change `test_two_runs_agree` to design 3: with `here`, the second run gets the same points shuffled with a fixed seed. It also checks that the two meshes are not identical. The other checks and limits stay. Its comment says that threads add numbers up in a changing order on large scans, that another order of points does the same here, and why it does not use threads.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py -k two_runs_agree` passes, and fails on the new check when the second run gets the points in the same order. Undo that afterwards.

## 2. The finished code on real scans and under stress

- [x] 2.1 Repeat 1.1 with the change.
  Verify: the two commands of 1.1, with `<scratch>/after/`, exit 0. Every share is within 0.1 points of the one before, and meshing is faster on both. Quote times and shares, before and after.
- [x] 2.2 Repeat the stress run through the new `_poisson`, without setting threads, in a script in `<scratch>` with Python's fault handler on. Three processes at a time, each with these scenes of `tests/shapes.py` in turn, at a measure of 1: `small_balls(2, 3)`, `small_balls(4, 5)` and `small_balls(4, 17)` with estimated normals, `ball((0, 0, 0), 8)` and `floor(30)`.
  Verify: `nix develop --command uv run python <scratch>/stress.py` exits 0 in all three processes, with at least 3,000 builds together (design, Risks). Quote the number. On a crash, stop and report.
- [x] 2.3 Run the check on the church. Never load its raw scan whole.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py <data>/boa_morte/raw/boa_morte.ply` exits 0. Quote time and memory of meshing, the number of triangles and the share that faces up. The last run had 267 s, 8.0 GB, 994,260 and 99.30 %, the day before 222 s and 7.8 GB. This scan is above the limit, so if meshing takes more than 300 s, run the check on `main` as well and compare.

## 3. Records and the whole

- [x] 3.1 Add a dated entry to `docs/arcs/open/scan-to-model/design-meshing.md`, in the style of those there: the crash and how often it was seen, that a race fits and is not proven, one thread up to 3 million points and why the limit is there, the table of times from `design.md`, what lost and why in one line each, and the results of group 2. Name no folder outside the repository.
  Verify: `git diff main -- docs/arcs/open/scan-to-model/design-meshing.md` shows only added lines, and every number says what it was measured on.
- [x] 3.2 Update `docs/arcs/open/scan-to-model/arc.md`. "Where work stopped": `surface-threads` is built and #12 is solved. Next is release 0.1.0 with `/release`, then whether the arc closes, which waits for the user. Known problems of meshing: the crash was never seen above 3 million points, where all threads still work; if it comes, the message asks to try again. Correct time, memory and number of triangles from 2.3. Leave `docs/HANDOFF.md` to the parent session.
  Verify: `node scripts/check-arc-status.mjs` passes, and `git diff --stat main -- docs` lists only `arc.md` and `design-meshing.md`.
- [x] 3.3 Run the full gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exit 0, with no new failure against main.

## Workflow follow-up

- The parent session writes `docs/HANDOFF.md`: #12 leaves "Next up".
