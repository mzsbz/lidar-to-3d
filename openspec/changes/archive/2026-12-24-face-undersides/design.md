# Design

## Context

`facing.py` decides on a thinned copy of the points. It looks at the copy from 48 directions. Whoever is seen gets a vote for the side it shows. The votes are then passed on between neighbours, and lose strength in every round.

What goes wrong on the raccoon, confirmed by experiment:

- All 48 directions lie in the upper half of a sphere. No underside is ever looked at from below.
- In the middle of the base there is one direct look, from above, and it is wrong. The right answers come from the rim, but they fade before they get there.
- The code can look a second time, without the points already decided. On the raccoon that never happens, because the first pass decides everything.

**About the numbers.** All come from trial scripts on 2026-12-23, none from the finished command, unless the text says so. "Copy" means the thinned copy of the points on which the side is decided. "Seeds" are runs with other random points, noise and signs. Lengths are in measures.

## Goals / Non-Goals

**Goals:** undersides of objects face down, and what is seen from above stays as good as it is.

**Non-Goals:** scans made indoors, walls and edges thinner than about 8 measures, and small flat boxes along the axes (see Risks).

## Decisions

### 1. Look from below as well, with a weight of 0.003

`_votes` takes every direction twice: as it is with weight 1, and reversed with weight 0.003. The weight counts for the votes and for their sum. The rest of the decision does not change, nor does `_outermost`. The weight is a named constant next to `_DIRECTIONS`, with a comment that says why it is so small: ground scanned from above shows its back to a look from below.

### 2. Pass the votes on for 100 rounds

`_ROUNDS` goes from 30 to 100. Neither half is enough alone:

| On the raccoon's copy, underside points that face up, of 4,377 | |
| --- | --- |
| today, 30 rounds | 885 |
| 60, 120, 300 rounds, no looks from below | 691, 483, 127 |
| looks from below and 100 rounds | 1 |

With looks from below and only 30 rounds, a tiny wrong spot stays in the raccoon's mesh.

The result does not hang on how the scan lies. The raccoon's copy was turned to 15 other positions, 8 of them also tilted by 2 to 10 degrees. Today 0 to 531 underside points face up, with the fix none in any of them.

### 3. What was tried and lost

- **A larger weight from below.** At 0.05, the ground under trees turns: 3.6 % of the church's copy and 4.9 % of the street's. At 0.25, only 86.6 % of the street seen from above faces up. At 1, only 57.5 % of the test town is right.
- **No looks from below, but spreading from well-seen parts into weakly seen ones.** It depends on a threshold, and no single one works. The raccoon was right at 0.03, but had 647 wrong points at 0.03 when grazing looks were ignored. Flat boxes needed 0.3, which turned roofs and walls on real scans.
- **Ignoring grazing looks.** No effect on the boxes.
- **300 rounds.** Better under the wide roof (100 %), but 66 s on the church's copy.

### 4. Tests on shapes, each with several seeds

The limits lie between what the fix reaches and what today's code reaches, with room to both where there is any. Shares are of the points of the underside, unless the line says otherwise. "Along the axes" means that the sides of the box run along X and Y; "turned" is a random angle about the vertical axis for each seed.

| Shape | Today | With the fix | Runs of each | Limit |
| --- | --- | --- | --- | --- |
| Figurine: base of radius 150, flat ring 25 wide, inside it a step of 4 and a dome of 8, a column on top | 69.8 to 91.0 % | 99.9 % or more | 24 | 99 % |
| The same, but one dome of 14 up to the rim | 25.7 to 51.5 % | 97.4 to 99.2 % | 24 | 95 % |
| Box 300 x 300 x 30 along the axes, tilted 0, 1 and 5 degrees | 54.5 to 87.6 % | 98.1 % or more | 30 | 95 % |
| The same, tilted 20 degrees | 99.4 % or more | 99.9 % or more | 10 | 95 % |
| Cube of 150 along the axes, tilted 0, 1, 5 and 20 degrees | 70.8 to 100 % | 97.3 % or more | 96 | 95 % |
| Box 120 x 120 x 15, turned, tilted 0, 1, 5 and 20 degrees | 94.0 to 100 % | 98.9 % or more | 96 | 95 % |
| Box 120 x 120 x 15 along the axes, level | 51.1 to 84.2 % | 87.1 to 97.3 % | 24 | 80 % |
| Covered ground, roof of 100 at a height of 12, roof of 200 at 20 | 100 % | 100 % | 24 | 99 % |
| Covered ground, roof of 300 at 20 | 100 % | 84.0 to 85.8 % | 24 | 80 % |
| Roof and open ground in all of these | 100 % | 100 % | 24 | 99 % |
| Mesh of the figurine, seen from the 48 directions below | 83.6 to 94.7 % shows its front | 100.00 % | 8 | 99.5 % |
| Mesh of the box 300 x 300 x 30 along the axes, seen the same way | 60.8 to 69.7 % | 99.07 to 99.82 % | 4 | 98 % |

In the tests of the figurines and the boxes, at least 98 % of the points outside the underside face the right way too. The trial set no number for them. The lowest share in the finished tests, with seeds 0 to 9, was 98.93 %, on the small box along the axes.

The existing tests of `test_facing.py` and `test_meshing.py` passed with the fix as they are.

### 5. `check_sample_scan.py` does not measure undersides

The church has no underside that was scanned. From below one sees the back of its ground, which is right, so a share would say nothing. The tests on generated meshes cover undersides, and the raccoon is checked once by hand. The church's check keeps guarding the time and what is seen from above.

## Risks / Trade-offs

- **[Small flat boxes along the axes keep a wrong part.]** With the fix, 87.1 to 97.3 % of the underside of a level box of 120 x 120 x 15 is right (24 seeds), and 58.8 to 92.4 % for 60 x 60 x 10. In finished meshes, 88.6 to 99.1 % and 67.9 to 97.3 % of what is seen from below shows its front (12 seeds each). Today it is 59.1 to 76.0 % and 48.6 to 89.2 %. The same boxes turned by a random angle are right in every mesh. Turning the grid through which the points are looked at does not help, so the cause lies elsewhere and is not known. → The fix is better in every size tried. The rest is issue #26, and the spec names the limit that holds.
- **[Covered ground turns over.]** Accepted by the user. Of the lowest surface that faces up on the copies, 1.15 % turned on the church, 0.54 % on the street and 4.3 % on the cropped tower. Whether each of these was right before was not checked. Under a roof of 300 at a height of 12, 76.4 to 77.3 % of the covered ground is right, under one of 200 at 12 it is 96.2 to 97.4 %. → Tests hold the sizes that work.
- **[A strip along thin edges gets wider.]** Accepted by the user on 2026-12-23. Along the thin edge of a stone tool, about 6 measures thick there, a strip showed its back before, and now a slightly wider one does. The 100 rounds cause it: on stones 1 to 3 they lose the same without the looks from below, to within 0.02 points. With the finished command, stone 1 goes from 98.27 to 98.09 % seen from the 48 directions above and from 97.42 to 97.20 % from below. All 11 stones were also meshed in one process with the old and the new settings, not with the finished command: 7 of them lose more than 0.1 points from above or below, none gets better, and 3 stay at 100 %. The worst are stone 2, with 0.32 points from above and 0.41 from below, and stone 8, with 0.36 and 0.37. → Fewer rounds are no way out: with 30, ground under roofs of 200 and 300 fails its tests. The strip is issue #27.
- **[Less is right from above.]** On the copies, what is seen from straight above and faces up goes from 98.92 to 98.92 % on the church, from 97.77 to 97.62 % on the street and from 96.15 to 95.95 % on the tower. → The church's check fails below 97 %, and the tasks compare the street before and after.
- **[It takes longer.]** 16 to about 26 s on the church's copy of 2.07 million points. → The church's check has a limit of 400 s for meshing, which took 225 s.
