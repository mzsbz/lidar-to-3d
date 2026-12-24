# Tasks

`<data>` is the folder `data/` of the main checkout. Its scans are only read. `<scratch>` is a folder outside the repository. Say of every number in the report what it was measured on. The machine has 15 GB of memory: run only one real scan at a time.

## 1. Thin shapes face outward

- [x] 1.1 Add the lens and the upright wall of design 4 to `tests/shapes.py`. The lens has the height of its upright edge as a parameter. Test them, the two plates and the small boxes in `tests/test_facing.py` with the limits of the first table and the seeds 0, 1 and 2, through `scanned` like the tests there. Test the share of the part in the table by itself, and that of the other points with at least 98 %. The test of the small box along the axes covers both sizes, its limit goes from 80 to 98 %, and its name no longer says "most of". Leave the other tests as they are.
  Verify: `nix develop --command uv run pytest tests/test_facing.py` fails for every seed of every new shape and of both small boxes, and only there. Quote the shares.
- [x] 1.2 In `tests/test_meshing.py`, add the lens and both small boxes to `test_a_closed_shape_shows_no_back_from_below`. Each shape has one limit for the view from above and one for the view from below. For the new shapes both are 99.5 %; the old ones keep theirs. Give the test a name that fits both views.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py` fails for every seed of the lens and of both small boxes, and only there. Quote the shares.
- [x] 1.3 Give `test_a_number_that_cannot_be_reached_is_said` the scene of design 5: balls of radius 5 in 17 rows, with `facing.outward` wrapped so that the normals of points below the middle of the balls are turned inward. Say in the test why. What it checks stays the same.
  Verify: `nix develop --command uv run pytest tests/test_meshing.py -k cannot_be_reached` passes now and again after 1.4. Quote both numbers of triangles.
- [x] 1.4 Work out the influence in `src/lidar_to_3d/facing.py` as in design 1 and 2, in a function of its own, for one neighbour of every point at a time. `mirrored` counts where `alike * mirrored >= 0`. Test first that two points at the same place give no warning and no value that is not a number. Bring the comment in `_decide` in line: it says why the line between the points matters.
  Verify: `nix develop --command uv run pytest tests/test_facing.py tests/test_meshing.py` passes, and once with the seeds 0 to 9 in the tests of 1.1 and 1.2, undone afterwards. Quote the lowest share for each shape.

## 2. Real scans, with the finished command

- [x] 2.1 Run stone tools 1, 2, 8 and 10 and the raccoon with `--keep-work`, once with this branch and once with the main checkout. In the kept `mesh.ply`, measure the share that shows its front from straight above with 400,000 rays, and from the 48 directions above and the 48 below with 20,000 rays each.
  Verify: `nix develop --command uv run lidar-to-3d <data>/stone_tools/1.ply -o <scratch>/stone1.glb --keep-work` and the same for the others exit 0. The least from the 48 above and the 48 below: stone 1 99.5 and 99.5 %, stone 2 98.8 and 98.7 %, stone 8 98.9 and 98.8 %, stone 10 99.0 and 96.5 %, raccoon 99.9 and 99.9 %. They are 0.1 to 0.5 points below the trial in `design.md`. Quote all shares, before and after; stop and report if one is missed.
- [x] 2.2 Do the same with the street.
  Verify: `nix develop --command uv run lidar-to-3d <data>/talamone/scan021.ply -o <scratch>/street.glb --keep-work` exits 0. It loses at most 0.6 points from straight above against the main checkout (0.33 in the trial). Quote all shares.
- [x] 2.3 Run the check on the church. Never load its raw scan whole.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py <data>/boa_morte/raw/boa_morte.ply` exits 0. Quote the time and memory of meshing (222 s and 7.8 GB before) and the share that faces up seen from above. It was 99.35 %, and 99.27 % in the trial; stop and report if it is below 99.0 %.
- [x] 2.4 Render stone 1 from above with headless Blender, before and after, with the backs in another colour, and look at both pictures.
  Verify: `nix develop --command blender --background --factory-startup --python-exit-code 1 --python <scratch>/render.py` exits 0 for both meshes. The strip near the tip shows in the picture from before, and no back shows in the one from after. Name both pictures in the report.

## 3. Records and the whole

- [x] 3.1 Add a dated entry to `docs/arcs/open/scan-to-model/design-meshing.md`, in the style of those there: the comparison with the mirrored normal and why, both causes, the hidden ground and the street that the user accepted, what is not solved, what lost and why in one line each (design 3), and the numbers of group 2 before and after. Name no folder outside the repository.
  Verify: `git diff main -- docs/arcs/open/scan-to-model/design-meshing.md` shows only added lines, and every number says what it was measured on.
- [x] 3.2 Update `docs/arcs/open/scan-to-model/arc.md`. "Where work stopped": `face-thin-edges` is built, #27 and #26 are solved. Next is preparing the release script, which the user agreed to, then #12 if it is easy, then release 0.1.0 and closing the arc. Known problems of meshing: correct time, memory, number of triangles and share. Take out the thin walls, the strip on stone tools and the small flat boxes, and put in their place what is left: knife-sharp edges, and level plates thinner than 8 measures along the axes. Hidden ground now includes ground under plants close above it. Leave `docs/HANDOFF.md` to the parent session.
  Verify: `node scripts/check-arc-status.mjs` passes, and `git diff --stat main -- docs` lists only `arc.md` and `design-meshing.md`.
- [x] 3.3 Run the full gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exit 0, with no new failure against main.

## Workflow follow-up

- The parent session writes `docs/HANDOFF.md`, closes #26 after the merge, and files the staged finding on knife-sharp edges and very thin plates.
