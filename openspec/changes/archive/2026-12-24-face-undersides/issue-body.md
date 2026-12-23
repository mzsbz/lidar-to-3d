Tracking issue for change `face-undersides`, part of the `scan-to-model` arc.

## Summary

The underside of the raccoon figurine's base has a round area, about 3 cm wide, whose surface faces inward instead of outward. Programs that hide the back of a surface show a hole there. This happens with FBX and OBJ in three.js. A GLB shows the area, with a ragged line around it. Other objects with a flat or slightly hollow underside are affected too. After this change, undersides of objects face down.

## Problem

The faces point the wrong way already in the mesh that the meshing stage writes, so export is not the cause: it keeps every triangle as it is.

Meshing finds the outside by looking at the scan from many directions, all of them from above or from the side. It never looks from below. In the middle of the raccoon's base there is one look from above, and it is wrong. The right answer from the rim fades before it gets there.

Evidence:

- Scan: the raccoon figurine by afinia3dprint, CC BY 4.0, https://zenodo.org/records/10341727, 526,325 points, 306,329 triangles with default options.
- `lidar-to-3d raccoon.ply -o raccoon.fbx --keep-work`, then the lowest 6 mm of `mesh.ply` in the kept folder, counting nearly horizontal triangles only: 46.8 cm2 face down and 10.2 cm2 face up. The latter lie from -1.4 to 1.9 cm in X.
- Looked at from below in three.js 0.188: the OBJ has a hole at that place, and the GLB, which is drawn from both sides, has a ragged line around it.
- On the church, the share of the surface seen from above that faces up is 99.4 % (`tests/check_sample_scan.py`). Undersides are not measured there.
- Generated closed boxes have the same fault. In meshes of a level box, 300 x 300 x 30 times as large as the detail, 61 to 70 % of what is seen from below shows its front (4 runs).

## Proposal

- Every direction is also looked at from the opposite side, below, with a very small weight of 0.003. It decides only where nothing better is known.
- What is decided is passed on between neighbours for 100 rounds instead of 30.
- Tests with a figurine on a hollow base, boxes of several sizes and tilts, ground under roofs, and finished meshes seen from below.

In a trial, the area of the raccoon's underside that faces up went from 10.0 to 0.0 cm2. Seen from below, 99.999 % of its mesh shows its front, before 93.9 %.

## Consequences

- Ground that is hidden from above, under trees or a wide low roof, can turn over a little. On the points used for the decision, 1.15 % of the church's lowest upward surface turned, 0.54 % of the street's, and 4.3 % of a single tower's. The user accepted this. What is seen from above stays nearly the same: 98.92 % before and after on the church, 97.77 to 97.62 % on the street.
- Deciding the side takes about 26 s instead of 16 s on the church, out of 225 s for meshing.
- Small flat boxes whose sides run along the axes of the scan get better but not right. In meshes of a box 120 x 120 x 15 times as large as the detail, 89 to 99 % of what is seen from below shows its front, before 59 to 76 % (12 runs each).
