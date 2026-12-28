Tracking issue for change `rebuild-nave`, part of the `agent-rebuild` arc.

## Summary

Behind its finished front, the rebuilt church is still a plain grey block. This change models the nave and the rear wing in Blender from the scan: the long red sides with their windows and doors, the tiled roofs, the back wall, the tall middle part and the barred windows, in the condition that the scan shows and with the same care as the front. Then only the surroundings and the final look are left of the church.

## Problem

- 85 entries of the parts list, 40 of the nave and 45 of the rear wing, have no script that builds them. In the pictures from the right side and from the air, most of what one sees is rough volumes.
- The large roof is not flat. It sags by up to 13 cm, and the kit can only build flat roofs.
- The check would need more memory than this machine has. On a church with all its roof tiles, the nave alone took 15 minutes and 14 GB of 15.
- The check cannot judge a tiled roof. The scan shows no waves of tiles, so a right roof fails almost as much as a wrong one.
- On the left side 40 % of the wall is burnt out white in the scan. Its shape is known there, its colour is not.
- No film camera shows the left side up close, or the back.

## Proposal

- **Both regions are built** in one change, because they share walls and roofs. Walls and roofs follow the measured shape, left and right each with its own numbers.
- **The kit gains** roofs that follow an uneven surface, single light tiles, tiles with about half the triangles, and low walls with piers.
- **The check becomes faster** with exactly the same results, measures tiles at their mean surface, and finds holes through which light falls into the closed building.
- **Three film cameras are added:** the left side and both rear corners.
- **The afternoon light becomes 4300 K** in place of 3700, as the user chose on 2026-12-28 when they approved the front with its towers.
- **The work goes in ten groups:** tools first, then the large shapes, right side, left side, top and back of the nave, lower and upper part of the rear wing. Then the finished towers are merged, and up to six rounds compare pictures with the scan. At the end five faults are built in on purpose, and the check has to find each.
- **It runs beside the change for the towers**, with a second modelling agent. The map of the arc gets a dated amendment for this.

## Consequences

- The user is not asked anything in between. What was decided in their place is written down in the arc.
- Where glare and leaves hide the left wall, its colours are invented in the manner of the right one, and marked so.
- The nave may have 1.4 million triangles, the rear wing 600,000 and the whole church 3.2 million. A full check has to stay below 15 minutes and 10 GB, by estimate it takes about 10 minutes, and nothing needs a graphics card.
- Nave and rear wing are built before the user has judged the front. If the look has to change, all of it changes.
- The six existing cameras and the numbers of the towers do not change. The ground stays rough.
- CI has neither Blender nor the scan. How these regions look and how near they are to the scan is proven only on the user's machine.
