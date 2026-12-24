# Design

## Context

`facing.py` decides on a thinned copy of the points. Whoever is seen from one of 96 directions gets a vote for the side it shows, and the votes are passed on between the 8 nearest neighbours for 100 rounds. How much a neighbour counts depends today only on how alike the two normals are, not on where the neighbour lies.

What goes wrong, confirmed by experiment:

- **Thin edges (#27).** At a thin edge, points of the top and of the bottom are neighbours, and their normals are parallel. So they push each other to the same side, although they should face opposite ways. Cutting only the links between points whose true sides disagree brought the wrong points on the copy of stone tool 1 from 232 to 1. Removing wrong votes instead changed nothing.
- **Small flat boxes (#26).** A few points get a wrong vote. Without those votes no point was wrong on any box; cutting links changed nothing. The sides of a box, which are right, cannot correct its underside, because across a right angle the influence is zero.

**About the numbers.** All come from trial scripts on 2026-12-24, none from the finished command, unless the text says so. "Copy" means the thinned copy of the points on which the side is decided. "Seeds" are runs with other random points, noise and signs. Lengths are in measures.

## Goals / Non-Goals

**Goals:** both sides of thin objects and the undersides of small boxes face outward, and what is seen from above stays as good as it is.

**Non-Goals:** knife-sharp edges, very thin level plates along the axes (see Risks), and scans made indoors.

## Decisions

### 1. Compare with the neighbour's normal mirrored along the line between the points

On an evenly bent surface, a point's normal is that of its neighbour, mirrored in the plane halfway between them. On a flat surface the mirroring changes nothing. Across the edge of a box it turns the normal of the one side into that of the other. So the mirrored normal says what the neighbour expects here.

With the normals n_i and n_j and the unit vector d from i to j:

```
alike    = n_i . n_j
mirrored = alike - 2 (n_i . d)(n_j . d)
```

`mirrored` takes the place of `alike` in the influence, which stays `x * |x| / neighbours`. Where the two have opposite signs, the influence is 0: these are faces that lie back to back or stacked, about which one says nothing about the other. The weight from below, the 100 rounds and everything else stay.

**Two points at the same place** have no line between them. There `mirrored` is `alike`. Dividing by the squared distance, with 1 in place of 0, does it without a square root and without a special case.

### 2. One neighbour at a time

The influence is worked out in a function of its own, for the first neighbour of every point, then for the second, and so on. The normals and the lines of all 8 at once would take about 0.8 GB on the church; today the normals alone take half of that. Written this way in a trial, the decision on the church's copy of 2.07 million points peaked at 1.47 GB, before 1.59 GB, and gave the same side as the approved trial for every point. It took 39.1 s, before 20.9 s.

Most of the additional time is a second look at everything: 35 of the 2.07 million points are reached by no vote in the first one. It is not worth a special case.

### 3. What was tried and lost

- **Mirrored everywhere, without the 0,** so that faces back to back push each other to opposite sides. Slightly better on stones (stone 2 shows 99.27 and 99.19 % of its front from above and below), plates (99.96 % and more) and knife-sharp edges. But it turns 14 % of the points of the church's copy and 11 % of the street's, two sheets 5 apart fall to 84 %, and the street's mesh to 95.04 % from straight above.
- **Weakening neighbours that lie across the surface.** Good on stones, but boxes get worse: 4 to 7 % of the underside of small level boxes is wrong.
- **Fading the influence where the signs disagree, instead of 0,** in two strengths. The same on stones within the noise, 1 to 1.5 points better on plates, and more hidden ground turned (5.5 and 5.1 % on the church's copy, against 4.86 %). The 0 is the simplest rule.
- **30 rounds with the new comparison.** Ground under roofs of 200 and 300 fails its tests.

### 4. Tests on shapes, each with several seeds

The limits lie between what the fix reaches and what today's code reaches. Ranges are over 12 seeds, the lowest and the highest. The tests use the seeds 0, 1 and 2. "Turned" is a random angle about the vertical axis for each seed, otherwise the sides run along X and Y.

Points, with two thirds of 2.25 points per square measure, as in `test_facing.py`:

| Shape and part | Today | With the fix | Limit |
| --- | --- | --- | --- |
| Box 60 x 60 x 10, level, underside | 70.56 to 91.26 % | 99.32 % or more | 98 % |
| Box 120 x 120 x 15, level, underside | 91.29 to 97.33 % | 99.99 % or more | 98 %, before 80 % |
| Plate 100 x 100 x 8, level, underside | 74.02 to 94.56 % | 99.83 % or more | 98 % |
| Plate 100 x 100 x 5, level, turned, underside | 4.22 to 5.21 % | 99.78 % or more | 98 % |
| Lens, level, lower half | 47.74 to 60.39 % | 100.00 % | 98 % |
| Lens, tilted 20 degrees, lower half | 78.83 to 84.24 % | 99.99 % or more | 98 % |
| Upright wall 5 thick, long sides | 53.85 to 84.84 % | 100.00 % | 99 % |
| The same, turned | 54.38 to 61.54 % | 100.00 % | 99 % |

The lens is closed and has a radius of 60. Its top and bottom are shallow domes 12 high, and between their rims is an upright edge 3 high. The wall is 100 long and 50 high, stands on a ground of 150 x 150 without points under it, and has a top.

Finished meshes, with one random point per square measure, seen from the 48 directions above and the 48 below, 4,000 rays each. This is how the evidence of #26 was measured.

| Shape, level | From below, today | From above, today | Both, with the fix | Limit |
| --- | --- | --- | --- | --- |
| Box 60 x 60 x 10 | 67.95 to 97.32 % | 99.52 to 99.96 % | 100.00 % | 99.5 % |
| Box 120 x 120 x 15 | 88.47 to 99.09 % | 99.64 to 100.00 % | 100.00 % | 99.5 % |
| Lens | 56.90 to 75.43 % | 98.47 % or more | 100.00 % | 99.5 % |

The large box, the cube, the figurines and the ground under roofs keep their limits. With the fix they are as good as today or better in 12 seeds, except the covered ground under the roof of 300, which goes from 84.04 to 83.91 % at the lowest, with a limit of 80 %.

### 5. The test of the message for a number that cannot be reached gets another scene

With the fix patched in, all tests of `test_facing.py` and `test_meshing.py` pass as they are, except `test_a_number_that_cannot_be_reached_is_said`. It meshes 289 balls of radius 4 and wants 100 triangles. Today only 54 % of the points on these balls face outward, the surface is ragged, and simplifying stops at 149. With the fix 100 % face outward, and simplifying reaches 100. The message is still right, but the scene no longer leads to it. None of the other scenes tried did: squares, half balls, twigs, smaller balls.

So the test makes the surface ragged itself. It wraps `facing.outward` and turns the normals of the lower half of every ball inward. With balls of radius 5, simplifying stops at 668 triangles with today's code and at 937 with the fix, far above the 110 where the message starts. What the test checks stays the same.

## Risks / Trade-offs

- **[More hidden ground turns over.]** Accepted by the user. Of the lowest surface that faces up on the copies, 4.86 % faces down on the church (1.15 % today), 10.3 % on the cropped tower (4.3 %) and 1.7 % on the street (0.5 %). On the church, 97 % of what turned has another layer 3 to 14 measures (5 to 25 cm) above it, mostly around the building, and 12 % of it is seen from any of the 48 directions above. That it is grass and plants is likely from its place and was not checked. Two sheets 5 apart go from 100 to 98.1 % of the points. → The spec says so. The tests of ground under roofs stay.
- **[The street loses a little from straight above.]** Accepted by the user. The numbers are below. → The tasks compare the street before and after.
- **[Knife-sharp edges are not solved.]** The same lens without the upright edge, so that top and bottom meet at 44 degrees, shows its front from below in 37.5 to 52.0 % of what is seen of the finished mesh (12 seeds), today in 1.6 to 1.7 %. By the formula, neighbours on the two sides that lie beside each other, and not one above the other, still push each other to the wrong side; that was not tested by itself. An upright edge of 2 is enough for 100.00 % (12 seeds). Whether what is left on stones 2, 8 and 10 has this cause was not checked. → The spec names it, and it is staged as a finding.
- **[Very thin level plates along the axes keep a wrong part.]** Plates 4, 5 and 6 thick show their front from below in 80.1 to 100 % of what is seen of the finished mesh (12 seeds each), today in 5.9 to 18.3 %. Turned, all are at 100.00 %. → The same.
- **[It takes longer.]** About 18 s more on the church. → The church's check has a limit of 400 s for meshing, which took 222 s.

Real scans, meshed in one process and not with the finished command. The share that shows its front, seen from straight above / the 48 directions above / the 48 below:

| Mesh | Today | With the fix |
| --- | --- | --- |
| Stone tool 1 | 100.0 / 98.07 / 97.23 % | 100 / 100 / 100 % |
| Stone tool 2 | 99.97 / 95.39 / 94.22 % | 99.96 / 99.15 / 99.06 % |
| Stone tool 8 | 99.61 / 97.26 / 97.14 % | 99.82 / 99.21 / 99.13 % |
| Stone tool 10 | 100 / 98.05 / 93.26 % | 100 / 99.34 / 96.89 % |
| Raccoon | 100 / 100 / 100 % | 100 / 100 / 100 % |
| Street | 96.01 / 73.86 / 28.80 % | 95.68 / 73.63 / 29.09 % |
| Church | 99.31 / 96.88 / 19.09 % | 99.27 / 96.78 / 19.22 % |

The street and the church were not scanned from below, so what is seen there from below is mostly the back of the ground, which is right.
