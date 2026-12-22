Tracking issue for change `ingest-scan`.

## Summary

The command stops at its first stage, because nothing reads the scan yet. This change makes it read a scan of any size without filling the machine's memory, and write the two thinned clouds the later stages work from. It also prepares those later stages for decisions made since: a scan without colours leads to a plain grey model, FBX is a third format, and a model stands at the scan's coordinates unless the user asks for one near zero.

## Problem

- `ingest.run` in `src/lidar_to_3d/ingest.py` raises `StageNotBuiltError`.
- Loading the 6.76 GB sample scan whole with Open3D takes 14.2 GB on a machine with 15 GB (`docs/arcs/open/scan-to-model/arc.md`).
- The stage boundaries built so far assume that every scan has colours, and export has no way to learn how far the scan was shifted.
- A working folder that cannot be deleted ends a successful run with a traceback. So does a full disk.

## Proposal

- Ingest reads the scan in pieces, in several processes. Points in one small cube become their average. The cubes follow the size of the scan, or the new option `--detail`.
- A damaged scan stops the run and names the line, or how many points are missing. Invalid points are skipped and counted.
- Every scan is shifted near zero while the run works on it, by whole metres, and both clouds record the shift.
- The model's vertices always stay near zero. A GLB or FBX will carry a transform that puts it at the scan's coordinates. With the new option `--move-to-origin` it has none, and `<name>.offset.json` next to it records the offset. An OBJ cannot carry a transform, so it always gets that file.
- Without colours, texturing is skipped and export gets the mesh.
- FBX is chosen by the extension `.fbx`.
- An existing file is refused before the run if the model could need its name.
- The project's rule on damaged files (#6) is corrected.

Rules: `docs/arcs/open/scan-to-model/design-ingest.md`.

## Consequences

- The command still writes no model. It now stops at meshing, and `--keep-work` leaves both clouds to look at. Writing the three formats, the transform and the offset file comes with export.
- In a trial, the sample scan took 40 seconds and 2.1 GB of memory, and kept 14 and 35 million points.
- While it runs, ingest needs disk space next to the output: about 3 GB for the sample scan.
- A very fine `--detail` on a large scan keeps nearly all points and needs memory and disk to match. Below a millionth of the scan's size it is refused.
