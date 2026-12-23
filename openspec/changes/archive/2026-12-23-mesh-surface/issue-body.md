Tracking issue for change `mesh-surface`.

## Summary

The command thins a scan and then stops, because nothing builds a surface yet. This change builds it: a mesh of about 1 million triangles that closes small gaps, leaves larger openings open and drops tiny loose pieces. The user can choose another number of triangles, and can stop the run at any moment.

## Problem

- `meshing.run` in `src/lidar_to_3d/meshing.py` raises `StageNotBuiltError`.
- Its rules depend on the detail of the thinned cloud, and no file records it.
- Open3D does not react to Ctrl-C while it computes, which takes up to 80 seconds at a time on the sample scan. When memory runs out there, the program dies without a message.
- The trial behind the rules produced a surface that was inside out. Taking "outward" from the highest points of a scan fails when these are spires and crosses.

## Proposal

- Gaps are closed and loose pieces removed up to ten times one measure: the larger of the detail and the distance between the points. That is 18 cm on the sample church, and 7 cm on a crop of one of its towers.
- New option `--triangles COUNT`, 1,000,000 by default and at least 100.
- The working cloud records its detail exactly, next to the shift.
- The front of the surface is the side that can be seen from outside, judged from 48 directions.
- When the distance between the points is clearly the larger one, the run says so, since a finer `--detail` would then hardly change anything.
- Meshing runs in a process of its own. Ctrl-C ends it at once, and a crash or lack of memory becomes a message.
- A run that would need more memory than is free is refused before the long steps, with a `--detail` that should fit.

Rules: `docs/arcs/open/scan-to-model/design-meshing.md`, which gets a dated entry for what measuring showed.

## Consequences

- The command still writes no model. It now stops at texturing, or at export for a scan without colours, and `--keep-work` leaves the mesh to look at.
- In a trial, meshing the sample scan took about 3.5 minutes and 7.5 GB of memory, and gave 995,004 triangles.
- The number of triangles is about what was asked for, not exact, and two runs on one scan differ slightly, by less than a millimetre on 99 % of the church.
- The measure is one number for the whole scan. Parts more than about twice as sparse as the rest get holes or disappear, unless `--crop` picks them out.
- With far fewer triangles than the default, small separate parts of a scan can disappear.
- Walls scanned from both sides and thinner than about 15 cm on the church may show their back on one side.
