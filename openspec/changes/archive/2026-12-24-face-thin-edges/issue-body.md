Tracking issue for change `face-thin-edges`, part of the `scan-to-model` arc.

## Summary

On thin objects, a strip along a thin edge can face inward. Programs that hide the back of a surface show a hole there. After this change, thin objects such as stone tools face outward on both sides, and so does the underside of small flat boxes (#26).

## Problem

The side is decided in `src/lidar_to_3d/facing.py`. Neighbouring points pass their decision on to each other, and how much a neighbour counts depends only on how alike the two normals are, not on where the neighbour lies. At a thin edge, points of the top and of the bottom are neighbours with parallel normals, so they push each other to the same side.

This is confirmed by an experiment on the thinned points of stone tool 1: cutting only the links between points whose true sides disagree brought the wrong points from 232 to 1.

#26 has another cause. A few points of a small box get a wrong vote, and the sides of the box cannot correct them, because across a right angle neighbours do not count at all. The same fix solves it.

Evidence, from before the change. Stone tool 1 of the project's test scans, meshed with the finished command on 2026-12-23. A measure is the distance that all limits of meshing are multiples of. The strip lies along the thin edge near the tip, where the stone is about 6 measures thick (median). The shares are of what is seen of the finished mesh, with 20,000 rays per direction.

| Shows its front | Before the fix for #21 | With it |
| --- | --- | --- |
| From 48 directions above | 98.27 % | 98.09 % |
| From 48 directions below | 97.42 % | 97.20 % |

- The strip was there before. The fix for #21 made it a little wider, because decisions are passed on for 100 rounds instead of 30. The user accepted that.
- Of the 11 stones, 7 lost more than 0.1 points from above or below through that fix. The worst are stone 2 (0.32 and 0.41) and stone 8 (0.36 and 0.37). Stones 6, 9 and 11 stayed at 100 %.
- Going back to 30 rounds is no way out: ground under wide roofs then faces down.

## Proposal

- Compare a point's normal with its neighbour's normal mirrored along the line between the two points. Around a bend or a box's edge, that is what the neighbour's side says about this one. Where the two comparisons contradict each other, the neighbour does not count.
- Tests with a thin plate, an upright wall, a lens with a thin edge and small flat boxes, and with finished meshes seen from above and below.

In a trial on 2026-12-24, meshed in one process and not with the finished command, with the same kind of rays:

| Shows its front, from 48 directions above and 48 below | Before | After |
| --- | --- | --- |
| Stone tool 1 | 98.07 and 97.23 % | 100 and 100 % |
| Stone tool 2 | 95.39 and 94.22 % | 99.15 and 99.06 % |
| Stone tool 8 | 97.26 and 97.14 % | 99.21 and 99.13 % |
| Stone tool 10 | 98.05 and 93.26 % | 99.34 and 96.89 % |

Generated boxes of 60 x 60 x 10 and 120 x 120 x 15 measures, along the axes, measured as in #26: 67.95 to 97.32 % and 88.47 to 99.09 % from below before, 100.00 % in all 12 runs of each after.

## Consequences

- More ground that is hidden from above turns over, mostly under something close above it, probably plants. On the thinned points, 4.86 % of the church's lowest upward surface faces down, before 1.15 %; on the street 1.7 %, before 0.5 %. The user accepted this.
- What is seen from straight above stays nearly the same: 99.31 and 99.27 % on the church's mesh, 96.01 and 95.68 % on the street's. The user accepted the loss on the street.
- Deciding the side takes about 39 s instead of 21 s on the church, out of about 222 s for meshing. Memory does not grow.
- Edges that run out to a knife's edge, and level plates thinner than 8 measures along the axes of the scan, get much better but can still face inward in part.
