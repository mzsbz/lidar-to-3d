# Proposal

Tracking issue: #20

## Why

The command stops before the last step, so a user gets no model. The rules for that step were settled with the user on 2026-12-23 in `docs/arcs/open/scan-to-model/design-export.md`. This change builds it, and with it the command works from start to end.

## Waits for the user

**Who writes GLB and OBJ.** The map says that Blender writes all models. The trials for this plan favour writing GLB and OBJ with our own code and keeping Blender for FBX. The plan is written that way, but it is not decided: task 1.1 stops the build until the user has agreed and `map.md` has the amendment. Decision 1 in `design.md` has the measurements, and "If the answer is no" says what changes in this plan.

## What Changes

Region: export in `docs/arcs/open/scan-to-model/map.md`, one rule of ingest, and the spine.

- **Export is built.** From the textured mesh, or the mesh of a scan without colours, it writes a GLB, FBX or OBJ, with every triangle, the scan's colours as a JPEG of quality 90, and Y up.
- **GLB asks for no added light** on the scan's colours and for both sides to be visible. The grey model gets light.
- **The model stands at the scan's coordinates** through a transform in GLB and FBX. With `--move-to-origin`, and always for OBJ, it stays near zero and gets the offset file.
- **The offset file explains itself for Y up.** Its sentence gives the sum for each axis. Today's sentence, "read with Z up", leaves the user guessing.
- **New: a remark when the scan lies far from zero.** At 500 km east and 4100 km north, Blender and Babylon.js show the church with a jagged roof and a figurine of 15 cm not at all. The run says so right after reading the scan and names `--move-to-origin`.
- **The image of an OBJ is `church.jpg`**, not `church.png`, also where existing files are refused.
- **An FBX without Blender is refused before the work starts**, not after minutes.
- **The shift is a number that single precision holds exactly.** Above 16,777,216 m whole metres are not. Coordinates with a zone number in front, such as 32,500,041, reach that, and Blender then puts the model 1 m off.
- **A full disk during a Blender script gives one sentence**, not 10,000 characters of traceback.
- **Removed:** the message for stages that are not built, `StageNotBuiltError`, and its tests and requirement.
- **README.md** says how to use the finished command and what to expect in viewers.

No decision of the user is changed. Not part of this change: an option for Z up in OBJ, smaller versions of the model, and tiles.

## Capabilities

### New Capabilities

- `pipeline-export`: what the finished model holds in each format, where it stands, what it asks of viewers, what the user is told, and what happens when writing it fails.

### Modified Capabilities

- `pipeline-command`: the image is a JPEG, an FBX without Blender is refused before the work, export can fail with a full disk, a kept folder after a success, and the requirement on stages that are not built goes away.
- `pipeline-stage-files`: the model's image is a JPEG, and the offset file's sentence is right for Y up.
- `pipeline-ingest`: the shift can be held exactly in single precision.
- `pipeline-blender`: a full disk is explained.

## Impact

- Code in `src/lidar_to_3d/`: `export.py` gains the stage. New are `glb.py`, `obj.py` and `images.py`, the last two shared with texturing, and the script `for_blender/export_fbx.py`. `pipeline.py`, `cli.py`, `blender.py`, `ingest.py`, `texturing.py`, `colouring.py` and `__init__.py` change a little.
- No new dependency.
- CI tests GLB and OBJ completely. FBX needs Blender, which CI does not have.
- On the church, trial scripts took 3 to 6 s and at most 0.9 GB for a format. The whole run takes about 6 minutes.
- Docs: `README.md`, `design-export.md`, `design-ingest.md`, `arc.md` and the terms in `openspec/config.yaml`.
