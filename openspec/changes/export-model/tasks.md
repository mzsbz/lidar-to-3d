# Tasks

## 1. Before anything else

- [x] 1.1 Check that `map.md` has the amendment from planning export: the project's own code writes GLB and OBJ, and Blender writes FBX. The user agreed to it on 2026-12-23, and the parent session writes it. If it is missing or says something else, stop and report.
  Verify: `grep -n "planning export" docs/arcs/open/scan-to-model/map.md` prints the amendment, and it gives GLB and OBJ to the project's own code.
- [x] 1.2 Measure the baseline: the number of tests and the time of the CI variant on this machine.
  Verify: `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0. Note its number of tests (871 when this was planned, 904 with Blender and GPU) and the time of pytest for task 7.3.
- [x] 1.3 Test the validator in `tests/test_gltf.py` (design 11), through a helper `tests/gltf.py` that runs `gltf_validator`, reads its report, checks the version in it, and fails on any error or warning with the messages of the report. A tiny correct GLB, built by hand in the test, passes. The same GLB with one defect at a time fails: an index out of range, a NaN position, a cut file, a normal of length 0, and a broken image, which is only a warning. It also fails when the command is missing, prints nothing, or prints something that is no report. Nothing is skipped.
  Verify: `nix develop --command uv run pytest tests/test_gltf.py` fails because `gltf_validator` is not found.
- [x] 1.4 Add `nix/gltf-validator.nix` and put it into both dev shells in `flake.nix`: `fetchurl` of `https://registry.npmjs.org/gltf-validator/-/gltf-validator-2.0.0-dev.3.10.tgz` with the hash `sha512-odJ4k0tRkGXiDGn78yDBg+fBbAIvBnXxh3RwAta0emSxGtyagFE8B4xELB1oYe3S5RD8Ci3uZAsZaascH2LAEQ==`, and a command `gltf_validator <file>` on `nodejs-slim` of the flake's nixpkgs that prints the whole report as JSON, without a limit on the number of messages. The comment in the file says why it is not Khronos' native program.
  Verify: `git add flake.nix nix`, then `nix develop --command uv run pytest tests/test_gltf.py` and `nix develop .#ci --command uv run pytest tests/test_gltf.py` pass. `nix path-info --derivation -r .#devShells.x86_64-linux.ci | grep -ci blender` prints 0. `grep node "$(nix develop .#ci --command sh -c 'command -v gltf_validator')"` shows a path in `/nix/store`.
- [x] 1.5 Add `trimesh` to the development packages (design 11). Test in `tests/test_models.py` that it reads an OBJ and a GLB written by hand in the test, each with two triangles back to back, one that names a corner twice and one without area, with exact positions, UVs and normals and in order. The helper that loads them in `tests/models.py` never uses `maintain_order`, which gives wrong UVs, and says so.
  Verify: `nix develop --command uv lock`, then `sh scripts/project.sh setup` and `nix develop --command uv run pytest tests/test_models.py` pass. `git diff pyproject.toml` shows `trimesh` only in the group `dev`.

## 2. What the stages share

- [x] 2.1 Test the OBJ layout in `tests/test_obj.py` (design 2 and 3). What `obj.write` gets, `obj.read` gives back to the last digit and in order, with UVs and without, also for random single-precision numbers from 1e-30 to 1e30, two triangles over the same corners, and a triangle that names a corner twice. With normals, each corner names the normal of its vertex, and `trimesh` reads positions and UVs exactly and normals to 0.0001. It raises a `LidarTo3dError` with the file's name for a file cut at every 50th byte that is not the end of a line, for one with a line of another kind, without triangles, with a corner that does not exist, with `nan`, and with bytes that are not text. A full disk names the file.
  Verify: `nix develop --command uv run pytest tests/test_obj.py` fails because `lidar_to_3d.obj` does not exist.
- [x] 2.2 Write `obj.py` from `_write_obj` and its helpers in `colouring.py`, and let `colouring.py` use it. Add `TexturedMesh.read`.
  Verify: `nix develop --command uv run pytest tests/test_obj.py tests/test_colouring.py tests/test_texturing.py` passes. A textured mesh written before and after the change from the same input has the same bytes: compare one with `cmp`.
- [x] 2.3 Test images in `tests/test_images.py`. A PNG written and read is the same. A JPEG of a photo-like image has the same size, the right way up, three channels, and differs by less than 4 of 255 on average. `/dev/full` gives the message that the file is incomplete for PNG and JPEG at 64 and 2048 px. Reading a PNG cut short, an empty one and a missing one raises an error with the file's name. Nothing of Open3D's own warnings is printed.
  Verify: `nix develop --command uv run pytest tests/test_images.py` fails because `lidar_to_3d.images` does not exist.
- [x] 2.4 Write `images.py`, with `write_image` from `colouring.py` moved there, and move its tests.
  Verify: `nix develop --command uv run pytest tests/test_images.py tests/test_colouring.py` passes. Then leave out the check of the end mark once and undo it: a test fails.
- [x] 2.5 Test in `tests/test_blender.py`, with the stand-in, that a script that fails after printing `No space left on device` gives an error of one sentence with the script's name and without the rest of the output, and that a script that succeeds after printing it is no error.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` fails on the first case.
- [x] 2.6 Change `run_script`, and give `blender.py` a function that says whether Blender can be found, with the text of design 9.
  Verify: `nix develop --command uv run pytest tests/test_blender.py` passes.
- [x] 2.7 Test the shift in `tests/test_ingest.py` (design 3): the middle 32500041 gives 32500040 and -32500041 gives -32500040; 16777215 and the numbers of the existing scenarios stay as they are; a stored position plus the shift is the position in the scan; a scan around 1e300 ends with a message and not with a traceback.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py` fails on the first case.
- [x] 2.8 Change `_shift` in `ingest.py`.
  Verify: `nix develop --command uv run pytest tests/test_ingest.py tests/test_thinning.py` passes.

## 3. The model's files

- [x] 3.1 Change the image's name to `.jpg` in the tests: `tests/test_export.py`, `tests/test_pipeline.py` (names, refusals, breaking stages, files that appear) and `tests/scene.py`, whose model gets a real JPEG. `colour.png` of the textured mesh stays.
  Verify: `nix develop --command uv run pytest tests/test_export.py tests/test_pipeline.py` fails on the new names, and `grep -rn "church.*\.png" tests` finds nothing.
- [x] 3.2 Test the offset file (design 6): the exact text for the shifts 500040 4100030 812 and -4 -7 -54, and the numbers of `offset` as before.
  Verify: `nix develop --command uv run pytest tests/test_export.py` fails on the text.
- [x] 3.3 Change `Model.files` and `Model.write_offset`.
  Verify: `nix develop --command uv run pytest tests/test_export.py tests/test_pipeline.py` passes.

## 4. The writers

- [x] 4.1 Add to `tests/models.py` (design 11) what `trimesh` does not read: the JSON and the image's bytes of a GLB, and a whole FBX with positions, UVs, normals, transform, material and image, with NumPy and the standard library alone. Test it on a GLB and an FBX put together by hand in `tests/test_models.py`.
  Verify: `nix develop --command uv run pytest tests/test_models.py` passes, and `grep -n "open3d\|lidar_to_3d\|bpy" tests/models.py` finds nothing.
- [x] 4.2 Test the normals in `tests/test_normals.py` (design 4):
  - On a generated ball every normal points outward and is within 2 degrees of the direction from the middle, and on a plane all are the same.
  - A tiny triangle folded over in a plane does not turn the normals of its corners by more than 1 degree.
  - Every normal has length 1 to 0.000001: also where two triangles lie back to back, for triangles without area, for a vertex without triangles, for positions of 1e-30 and 1e15, and for random triangles.
  - Where the triangles cancel, the normal is that of the largest one.
  Verify: `nix develop --command uv run pytest tests/test_normals.py` fails because `lidar_to_3d.normals` does not exist.
- [x] 4.3 Write `normals.py`.
  Verify: `nix develop --command uv run pytest tests/test_normals.py` passes. Then leave out the rule for cancelled sums once and undo it: a test fails.
- [x] 4.4 Test the GLB in `tests/test_glb.py` (design 3 to 5). The rectangle of `tests/scene.py` and a generated ball with random UVs, a triangle twice, two back to back and one without area.
  - Every GLB the tests write passes the validator without an error or a warning.
  - Every triangle is there in order, positions exact after (x, z, -y), UVs within 1e-7, fronts to the same side, the image's bytes unchanged.
  - Normals have length 1, point outward on the ball, and are the same for all vertices at one position, on both sides of an edge in the UVs.
  - The transform is exactly the shift for 500040 4100030 812 and 32500040 5800031 812, and is missing with `--move-to-origin`.
  - The file has no extension, no lamp and no path. With colours the material is the image as base colour, without gloss, and without colours it is 0.6 grey. Both sides always.
  - A model of more than 4 GB, faked by its numbers, is refused. A full disk names the file.
  Verify: `nix develop --command uv run pytest tests/test_glb.py` fails because `lidar_to_3d.glb` does not exist.
- [x] 4.5 Write `glb.py`.
  Verify: `nix develop --command uv run pytest tests/test_glb.py` passes. Then, one at a time and undone again: do not turn V over, leave out the minus in (x, z, -y) for the positions, then for the normals, swap two corners, leave out `doubleSided`, work out the normals after the split for the UVs. Each makes a test fail.
- [x] 4.6 Test the stage for GLB and OBJ in `tests/test_export.py`, without Blender on the path. From `scene.textured_mesh` and `scene.mesh`, with and without `--move-to-origin`: exactly the files of the model, the content through `tests/models.py`, the GLB through the validator, the same normals in GLB and OBJ, each corner with its colour in the image, the same image bytes in GLB and OBJ. For every model with an offset file, the sums of its note, read from the text, lead from each vertex to the position in the scan. Files of `my chürch v2.obj` name each other rightly. The OBJ's material is the one of design 5. Nothing but the model is left in the working folder, also after a damaged OBJ, a damaged image, a full disk for each file, and Ctrl-C. The line about the offset file appears only for models that have one. Remove the test that the stage is not built.
  Verify: `nix develop --command uv run pytest tests/test_export.py` fails with `StageNotBuiltError`.
- [x] 4.7 Write `export.run` and `export.build` for GLB and OBJ (design 2).
  Verify: `nix develop --command uv run pytest tests/test_export.py` and `nix develop --command pyright` pass.
- [x] 4.8 Test the FBX, marked `blender`, with the same demands as in 4.4 and 4.6 where they apply, and: every normal in the file is equal to the one of `normals.py`; the material is white under the image, or 0.8 grey without one, and its gloss is black; neither the name of the working folder nor of the home folder is in the file; `church.FBX` keeps its name; the image is inside. Blender opens GLB, FBX and OBJ of the rectangle with the right corners, colours and place and with normals within 1 degree, and shown position + offset is the scan's position for the OBJ. In CI, with a stand-in: a script that fails leaves nothing.
  Verify: `nix develop --command uv run pytest tests/test_export.py` fails on the new cases.
- [x] 4.9 Write `for_blender/export_fbx.py` and call it. It stores the normals as `custom_normal` on the points. It checks that the two functions it replaces exist and that Blender's transform is exactly the shift.
  Verify: `nix develop --command uv run pytest tests/test_export.py` and `nix develop --command pyright` pass. Leave out each of the two replacements and the normals once and undo it: a test fails each time. `nix develop --command sh -c 'd=$(mktemp -d) && uv build --wheel -o "$d" && python -m zipfile -l "$d"/*.whl'` lists the script.

## 5. The command

- [x] 5.1 Test in `tests/test_pipeline.py` and `tests/test_cli.py`:
  - An FBX without Blender exits 2 before a file is made and says that GLB and OBJ do not need it. GLB and OBJ start.
  - The remark on the distance (design 8) appears after ingest and before meshing, for GLB and FBX at 4,100,030 m with a detail of 0.018 m, and not at 100,000 m, for an OBJ, or with `--move-to-origin`.
  - The installed command, without Blender on the path, writes a GLB and an OBJ, with colours, without, and from a black scan: exit 0, empty stderr, only the model's files, a GLB that passes the validator, and positions that lead back to the scan. This replaces the tests that expect the stop at export, also in `tests/test_unusual_scans.py`.
  - A scan far from zero, 32,500,041 and 5,800,031 m, comes out at its place within 1 cm.
  - With `--keep-work` the folder holds the clouds, the mesh and the textured mesh, and no empty folder.
  - Ctrl-C once and three times, and the killed command, while the image is compressed at 8192 px and while a stand-in for Blender computes: exit 130 within 2 s, only "Interrupted", an empty folder, no process left. The process that compresses killed: the message about memory.
  - The help for `--move-to-origin` says that some programs cannot show a model far from zero properly.
  - Remove the tests of `StageNotBuiltError`.
  Verify: `nix develop --command uv run pytest tests/test_pipeline.py tests/test_cli.py tests/test_unusual_scans.py` fails on the new cases.
- [x] 5.2 Change `pipeline.py` and `cli.py`, and remove `StageNotBuiltError` with its handling.
  Verify: the same command passes, and `grep -rn "StageNotBuilt\|not built" src tests README.md` finds nothing.

## 6. The command on real scans

- [ ] 6.1 Extend `tests/check_sample_scan.py`: the command exits 0 with a GLB. The check reads it with `tests/models.py`: the triangles of the kept textured mesh, in place in the scan, the normals and the image, and runs the validator on it. Then it runs `export.run` for OBJ and FBX on the kept folder and checks them in the same way. Limits for each format: 20 s and 3 GB for all processes of export together. Correct its opening text.
  Verify: `nix develop --command uv run python tests/check_sample_scan.py <data of the main checkout>/boa_morte/raw/boa_morte.ply` exits 0. Quote the time, memory and sizes in the report.
- [ ] 6.2 Use the command by hand as a user would, in a terminal: the street as GLB, the raccoon as OBJ, a stone tool as FBX, and the tower, cropped with `14 -3 -36 22 5 -20`, as GLB with `--move-to-origin`. Make a scan of the raccoon moved to 500 km east and 4100 km north and run it as GLB. Press Ctrl-C during export. Fill the disk during export: a small `tmpfs` as the output folder, made with `unshare -rm`, once for GLB and once for FBX. Read every message and fix any that does not say what to do.
  Verify: quote the output of each run in the report. `pgrep -fa "blender|multiprocessing.spawn"` finds nothing afterwards, and the output folders hold only finished models.
- [ ] 6.3 Look at the finished files of 6.1 and 6.2 in programs other than Blender, without sending any file to a service. The validator has already run in the tests and in 6.1. Run it on the GLBs of 6.2 as well. Build `chromium` and `f3d` with `nix build github:NixOS/nixpkgs/<rev of flake.lock>#...`, and install `three`, `babylonjs`, `babylonjs-loaders` and `puppeteer-core` with npm, all in a scratch folder outside the repository. Pages served on 127.0.0.1 load the files, with lights, in headless Chromium (`--use-angle=swiftshader`). F3D needs `--rendering-backend=egl --load-plugins=assimp`. Look at GLB, FBX and OBJ, with colours and grey, near zero and far, whole, from close by and from behind. Look for facets on the raccoon, lines at the edges of patches, and dark or smeared edges on the church's tower, ledges and arches. Render each format with headless Blender too.
  Verify: `nix develop --command gltf_validator <each GLB>` reports no error and no warning. Name each picture in the report with what it shows, and say what was not looked at. The table of design 7 holds, or the differences are named.

## 7. Records and the whole

- [ ] 7.1 Rewrite `README.md`: no "not finished", the command without `--keep-work`, one short table of the formats with what each needs and does (files, light, both sides, place, Blender only for FBX), that an OBJ needs its `.mtl` and `.jpg` next to it, what to do when a model looks jagged or is missing (`--move-to-origin`), and which programs were tried. In "How it works", the program writes GLB and OBJ, and Blender FBX.
  Verify: every command in `README.md` runs as written with a scan in place of `scan.ply`. Quote them in the report.
- [ ] 7.2 Update the arc. In `design-export.md`, answer "Not known yet" with a dated entry in the style of `design-texturing.md`: every decision of `design.md` that a user or a later change can meet, the comparison of the normals, the table of programs, and the time and memory measured in 6.1, each number with its source. In `design-ingest.md`, a dated entry for the shift and for the sentence of the offset file. In `arc.md`, tick export and replace the next step and the known problems of export. Leave `map.md`, `docs/HANDOFF.md` and the closing of the arc to the parent session. With the `openspec` skill, correct `openspec/config.yaml`: the program writes GLB and OBJ, Blender writes FBX and unwraps when xatlas fails. In the playbook of `CLAUDE.md`, the row for exported models says that a GLB also has to pass the validator through `tests/gltf.py`, without an error or a warning.
  Verify: `node scripts/check-arc-status.mjs` passes, `openspec instructions design --change export-model --json` shows the new text, and `git diff --stat main -- docs` lists only the three files besides `map.md`, and `git diff main -- CLAUDE.md` only that row.
- [ ] 7.3 Run the full gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped or deselected, and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0 and takes at most 20 s longer in pytest than in 1.2.

## Workflow follow-up

- `map.md`: the amendment of task 1.1, the regions (`obj.py` and `images.py` belong to the spine, `glb.py`, `normals.py` and `for_blender/export_fbx.py` to export), and decision 5, "whole metres", which above 16,777,216 m are now the nearest number that single precision holds. The parent session writes them.
- With this change every stage of the arc is built. Whether it closes, or stays open for the known problems in `arc.md`, is for the user and the parent session.
