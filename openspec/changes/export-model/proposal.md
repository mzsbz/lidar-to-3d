# Proposal

Tracking issue: #20

## Why

The command stops before the last step, so a user gets no model. The rules for that step were settled with the user on 2026-12-23 in `docs/arcs/open/scan-to-model/design-export.md`. This change builds it, and with it the command works from start to end.

## A change to the map

The map says that Blender writes all models. The user agreed on 2026-12-23 that our own code writes GLB and OBJ, and Blender only FBX. The parent session writes the amendment, and task 1.1 checks that it is there before anything is built. Decision 1 in `design.md` has the comparison with Blender and two libraries.

## What Changes

Region: export in `docs/arcs/open/scan-to-model/map.md`, one rule of ingest, and the spine.

- **Export is built.** From the textured mesh, or the mesh of a scan without colours, it writes a GLB, FBX or OBJ, with every triangle, the scan's colours as a JPEG of quality 90, and Y up.
- **The viewer lights the model as it does by default.** The file holds no lamp and asks for nothing about light. A GLB asks for both sides to be visible.
- **Smooth normals in every format**, with colours and in grey. Without them viewers show single triangles: stripes on the raccoon figurine, and speckled walls and ledges on the church.
- **The model stands at the scan's coordinates** through a transform in GLB and FBX. With `--move-to-origin`, and always for OBJ, it stays near zero and gets the offset file.
- **The offset file explains itself for Y up.** Its sentence gives the sum for each axis. Today's sentence, "read with Z up", leaves the user guessing.
- **New: a remark when the scan lies far from zero.** At 500 km east and 4100 km north, Blender and Babylon.js show the church with a jagged roof, and a figurine of 15 cm as two flat strips or not at all. The run says so right after reading the scan and names `--move-to-origin`.
- **The image of an OBJ is `church.jpg`**, not `church.png`, also where existing files are refused.
- **An FBX without Blender is refused before the work starts**, not after minutes.
- **The shift is a number that single precision holds exactly.** Above 16,777,216 m whole metres are not. Coordinates with a zone number in front, such as 32,500,041, reach that, and Blender then puts the model 1 m off.
- **A full disk during a Blender script gives one sentence**, not 10,000 characters of traceback.
- **The official Khronos glTF validator is part of the automatic tests**, in CI too. An error or a warning fails the test, and so does a missing validator. OBJ and FBX have no official open validator, so an independent library reads the OBJ back, and Blender and a reader of our own the FBX.
- **Removed:** the message for stages that are not built, `StageNotBuiltError`, and its tests and requirement.
- **README.md** says how to use the finished command and what to expect in viewers.

No decision of the user is changed. Not part of this change: an option for Z up in OBJ, smaller versions of the model, and tiles.

## Capabilities

### New Capabilities

- `pipeline-export`: what the finished model holds in each format, where it stands, how its surface is shaded, what the user is told, and what happens when writing it fails.

### Modified Capabilities

- `pipeline-command`: the image is a JPEG, an FBX without Blender is refused before the work, export can fail with a full disk, a kept folder after a success, and the requirement on stages that are not built goes away.
- `pipeline-stage-files`: the model's image is a JPEG, and the offset file's sentence is right for Y up.
- `pipeline-ingest`: the shift can be held exactly in single precision.
- `pipeline-blender`: a full disk is explained.

## Impact

- Code in `src/lidar_to_3d/`: `export.py` gains the stage. New are `glb.py` and `normals.py`, then `obj.py` and `images.py`, which texturing shares, and the script `for_blender/export_fbx.py`. `pipeline.py`, `cli.py`, `blender.py`, `ingest.py`, `texturing.py`, `colouring.py` and `__init__.py` change a little.
- No new dependency for users. For development, `trimesh` (MIT) comes in as a Python package, and the validator (Apache-2.0) through `nix/gltf-validator.nix`, pinned by its hash and without npm. Both dev shells get it. It adds 378 KB, because the Node it runs on is already there.
- CI tests GLB and OBJ completely. FBX needs Blender, which CI does not have.
- On the church, trial scripts took 4 to 7 s and at most 1 GB for a format. The normals make the GLB 10 MB and the OBJ 38 MB larger. The whole run takes about 6 minutes.
- Docs: `README.md`, `design-export.md`, `design-ingest.md`, `arc.md`, the terms in `openspec/config.yaml`, and one row of the playbook in `CLAUDE.md`.
