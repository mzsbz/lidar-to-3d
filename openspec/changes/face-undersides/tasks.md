# Tasks

`<data>` is the folder `data/` of the main checkout. Its scans are only read. Say of every number in the report what it was measured on.

## 1. Undersides face down

- [x] 1.1 Add the shapes of design 4 to `tests/shapes.py`: the figurine, with and without the flat ring, and a ground with a roof above it. The figurine is closed: the top of the base has no points under the column. Then test them in `tests/test_facing.py` with the limits of the table and seeds 0, 1 and 2. A seed picks two thirds of the points of a surface with 2.25 points per square measure, the noise and the signs, and for the turned box the angle. The normals go through `blended`, as in the tests there. Test the share on the underside, or on the covered ground, by itself, not only the share of everything. Leave the existing tests as they are.
  Verify: `nix develop --command uv run pytest tests/test_facing.py` fails for every seed of both figurines and of the large box at 0, 1 and 5 degrees. The cube and the smaller boxes may pass with some seeds. The tests of ground under roofs and the existing tests pass. Quote the shares.
- [x] 1.2 Test in `tests/test_meshing.py` that a closed shape seen from below shows no back. Mesh the figurine and the box of 300 x 300 x 30, with one point per square measure, in this process like the tests around it. Look at each with parallel rays from the 48 directions of `facing` reversed, 4,000 rays each, and count the first triangles that show their front. Limits from design 4, seeds 0, 1 and 2. From above at least 99 % shows its front.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` fails for every seed of both shapes, only on the share from below. Quote the shares.
- [x] 1.3 Look from below in `_votes` with a weight of 0.003 and set `_ROUNDS` to 100 (design 1 and 2). Bring the opening text of `facing.py` and the docstrings of `_votes` and `_directions` in line with it.
  Verify: `nix develop --command uv run pytest tests/test_facing.py tests/test_meshing.py` passes, and once with seeds 0 to 9, undone afterwards. Quote the lowest share for each shape, and how much longer `test_meshing.py` takes. Then put back the weight 0 and the 30 rounds, one at a time and undone again, and quote which tests fail.

## 2. Real scans, with the finished command

- [x] 2.1 Run the raccoon with `--keep-work`, as OBJ and as FBX. In the kept `mesh.ply`, measure the area of nearly horizontal triangles in the lowest 6 mm that face up, and the share of fronts seen from below as in 1.2. Look at the OBJ and the FBX from below in three.js, which hides backs. Task 6.3 of `openspec/changes/archive/2026-12-23-export-model/tasks.md` says how to set it up, in a scratch folder outside the repository.
  Verify: `nix develop --command uv run lidar-to-3d <data>/raccoon/raccoon.ply -o <scratch>/raccoon.obj --keep-work` and the same with `.fbx` exit 0. At most 0.2 cm2 face up (10.0 before and 0.0 in the trial), and at least 99.9 % shows its front from below (93.9 before and 99.999 in the trial). The pictures show the base without a hole. Name them in the report.
- [x] 2.2 Run the check on the church. Never load its raw scan whole.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py <data>/boa_morte/raw/boa_morte.ply` exits 0. Quote the time and memory of meshing (225 s and 8.1 GB before) and the share that faces up seen from above. It was 99.4 %; stop and report if it is below 99.0 %.
- [x] 2.3 Run the street and one stone tool with `--keep-work`, once with this branch and once with the main checkout. Compare the kept meshes: the street seen from straight above, the stone from the 48 directions above and the 48 below. Render both from above, and the stone from below, with headless Blender with backs in another colour, and look at the pictures.
  Verify: `nix develop --command uv run lidar-to-3d <data>/talamone/scan021.ply -o <scratch>/street.glb --keep-work` and the same with `<data>/stone_tools/1.ply` exit 0. The street loses at most 0.5 points (0.15 on the copy in the trial). The stone loses at most 0.3 points from above and from below, with 20,000 rays per direction. Quote all shares.
  The first limit for the stone was 0.1 points. It was missed, and the user accepted the loss on 2026-12-23. Measured on the finished meshes, main against this branch: stone 98.27 and 98.09 % from above (-0.19), 97.42 and 97.20 % from below (-0.23); street 96.36 and 96.20 % (-0.17).

## 3. Records and the whole

- [x] 3.1 Add a dated entry to `docs/arcs/open/scan-to-model/design-meshing.md`, in the style of the one there: undersides are looked at from below, what covered ground and thin edges may do and that the user accepted both, what lost and why in one line each, and the numbers of group 2.
  Verify: `git diff main -- docs/arcs/open/scan-to-model/design-meshing.md` shows only added lines, and every number says what it was measured on.
- [x] 3.2 Update `docs/arcs/open/scan-to-model/arc.md`. In "Where work stopped", take out #21. Next is #27, the strip along the thin edge of a stone tool that faces inward, looked at together with #26, small flat boxes, which may have the same cause; that is a guess. Then #12. The user confirmed this order. After that comes closing the arc, which the user has not confirmed. In the known problems of meshing, correct the time, and add covered ground, thin edges and small flat boxes along the axes. Leave `docs/HANDOFF.md` to the parent session.
  Verify: `node scripts/check-arc-status.mjs` passes, `grep -n "#21" docs/arcs/open/scan-to-model/arc.md` finds nothing, and `git diff --stat main -- docs` lists only `arc.md` and `design-meshing.md`.
- [x] 3.3 Run the full gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exit 0, with no new failure against main.

## Workflow follow-up

- The parent session writes `docs/HANDOFF.md`: #21 leaves "Next up", and #27 with #26 comes before #12.
- The findings on small flat boxes and on thin edges are filed as #26 and #27.
