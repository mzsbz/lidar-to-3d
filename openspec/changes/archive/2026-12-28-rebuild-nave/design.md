# Design

## Context

See proposal.md for the reasons. The change follows the arc's [map](../../../../docs/architecture/church-rebuild.md), [design-look.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md), [design-blueprint-and-checks.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-blueprint-and-checks.md) and what [the front](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/2026-12-27-front.md) decided. It fills the regions **nave** and **rear_wing**. The regions of the map fit. Its order and its "one agent at a time" do not any more, and decision 2 amends them.

The branch starts at `ba05617` and has the first group of `rebuild-towers` (`0d8b586`): `view --points`, the limit of 1 cm for each thing, the builders of uneven bodies in the kit, and light panes.

The numbers below were measured while planning, on 2026-12-27, with throwaway scripts outside the repository. Pictures, proposed outlines and tables of heights are in `out/church/plan-nave/` of the worktree. They are a start for `modeller` and not a substitute for its own measurements.

| What | Found |
| --- | --- |
| Points | nave 74.5 million, rear wing 24.2 million. The nave's roof has 1.5 million of them (2 %), the roofs of the wing 0.44 million |
| Lean, in mm for each metre up | nave: left 2 outwards, right **21 outwards** and not in a straight line, back 8 to the front. Wing: left 8 inwards, right 3 outwards, back 10 to the front, upper left 7 outwards, upper right not clear |
| Long walls as one leaning plane | 28 to 71 % of the places within 1 cm |
| The same with measured places every 2, 1 and 0.5 m | median 3.4 to 6.3, 1.7 to 3.5 and 0.9 to 3.1 mm. Only the upper right wall of the wing is worse, 7.4 mm at 1 m, because it has few points |
| Roof slopes | nave 27.0 and 28.3 degrees (left and right), low roofs 20.2 and 21.0, upper roof 28.3 and 29.5 |
| Roofs against one flat plane | nave: median 2.31 and 1.82 cm, with bends from -13 to +8 cm. Low 0.95 and 1.11, upper 0.99 and 1.05 cm |
| Roofs against heights every metre | nave 0.58 and 0.56 cm, low 0.77 and 0.83, upper 0.59 and 0.62 |
| Tiles | columns 20.1 cm apart, courses 36.9 cm. The step of a course shows in the points, the wave of a tile does not: less than 1.5 mm. In the colours it does |
| Left nave wall | 40 % of its area is burnt out white, and shape is known nearly everywhere. The right wall has 1 % |
| Nearly the whole of every roof | is thinly scanned (81 to 99 % of its squares) |

## Goals / Non-Goals

**Goals:**

- Church, front and back, looks like one building by one standard, in all nine film cameras.
- A flat roof, a left wall copied from the right, a missing pipe and a hole in a roof are found by the check and not by luck.
- The whole church can still be checked on this machine.

**Non-Goals:**

- An inside. Behind each pane it is dark, as the kit's dark glass has it. Rooms are closed, so that no light falls out of or into them.
- The platform, the ramp and the ground along the walls. Walls go on 30 cm or more below the ground of the volumes, so that the surroundings can be laid against them.

## Decisions

### 1. No stop for the user

As for the front and the towers. `modeller` decides by the scan and the agreed design, and the last group writes the decisions into a dated document. Decided by the user on 2026-12-27: the full standard also at the back, one change for both regions, a second `modeller` beside the towers, full gates only at the end, and no questions in between. Decided in planning, in their place:

| Question | Decision | Reason |
| --- | --- | --- |
| Marks: how many | every repair, large stain, crack and writing that the list names or that is 30 cm or longer. Smaller ones only where a film camera has 60 pixels or more for each metre: the right nave wall | the back is seen with at most 62 pixels for each metre, where 5 cm are three pixels |
| Who draws the outlines | `modeller` by hand, from the program's proposals on the right wall only | proposals on the right nave wall are mostly real repairs (128, of which frames and shadows have to go). On the left wall they follow the edges of shadows, and on the back of the wing they miss both pale bands |
| Left wall under the glare | its shape as measured. Its colour in the manner of the right wall, with own marks, *invented*. What is seen in the shade of the lower third is copied | as the arc decided with the look |
| Pale yellow patches at the foot of the wing's right wall | marks, not a new colour | as `design-look.md` has them |
| Borders between photos, shadows of leaves, cables and railings, the woman before the back wall, birds | left out | they are not on the building |
| Flaking of the red wall | the ledges become longer and slant, as the scan shows, with the right wall | `design-look.md` leaves this to the nave. The sample stays approved, and gets a second one beside it |

### 2. The map is amended

What was wrong: decision 7 of the map lets one agent work at a time, and its order lets the nave wait until the user has judged front and towers. The computer is idle most of that time, because the time goes into the agent's thinking. So the user decided on 2026-12-27 that nave and rear wing are built at the same time as the towers, by a second `modeller`, and before that judgement.

The new rule: **one `modeller` for each change, and two changes at a time if they fill different regions.** Regions, ownership and the rest of the order stay. No region that is already filled becomes invalid. If the user does not like the look of the front, what they say is repaired in the kit and in all three regions. It counts as the first amendment, so `arc.md` says `amendments: 1`.

### 3. Who owns what while two changes run

| File | Owner | This change |
| --- | --- | --- |
| `volumes.py` | towers: everything of `Tower` and the front. This change: the names `NAVE_*`, `WING_*`, `RIDGE`, the rough shapes and zones of the two regions | reads the towers' numbers, never changes one. A needed change is reported to the parent |
| `parts.toml` | each its own entries. New numbers: towers from 216, this change **from 224**, which were 260 and up until the merge | keeps to the blocks of nave and rear wing. New entries stand at the end of its own blocks. The numbers must not have gaps, so 216 to 259 stood under `retired` until the merge closed the gap (task 8.1). Since then only 201 is there, which the towers took off the list |
| `kit/` | towers: mouldings, round windows. This change: `roofs.py` and new files | a change of any other kit file is reported first |
| `checks.py`, `surface.py`, `thin.py`, `page.py` | this change, from now on | the towers have finished their part of the tools. Their group 8 may change limits |
| `reasons.toml`, `rebuild/README.md`, `design-look.md`, `design-blueprint-and-checks.md` | both, by adding | adds blocks or sections of its own and does not rewrite others |
| `tests/test_rebuild_church.py`, `tests/test_rebuild_assembly.py` | both | one line each will conflict: the budgets and the empty regions. Both sides are kept |
| `building.toml` | this change | cameras and rooms |

**Specs.** The towers add to `rebuild-checks` *Distance for each thing* and *A thing's distance can be explained*, and to `rebuild-kit` *Single panes of a round window can differ* and *The edge of a moulding can be crumbled*. This change adds requirements with other names, and modifies only `rebuild-film`, which the towers do not touch. So the order in which the two are archived does not matter. *Relief that the scan cannot show* builds on the distance for each thing, which is in the code of this branch already. After the merge `openspec validate --all --strict` proves that they fit.

**Heavy commands** (check, film, samples, build, page, tests with Blender, the gates) run one at a time over both changes, because two checks at once do not fit into 15 GB. The parent gives each agent the lock for it.

### 4. The shape comes from tables, not from planes

Each long wall is a `Face` of the kit with measured places about every metre along and up. That brings the median below 4 mm, and finer places only follow noise. The upper right wall of the wing gets places every 2 m and a look at its section, since the scan has hardly 100,000 points on it.

Tables of numbers stand in `rebuild/church/nave/` and `rebuild/church/rear_wing/` in files that hold nothing else. Left and right have their own, and a test compares them: no table of three numbers or more is the same in both, mirrored or not.

| Folder | Files |
| --- | --- |
| `nave/` | `left.py`, `right.py`, `roof_heights.py` (measures only), `walls.py` (81 to 90, 212), `windows.py` (91 to 95, 102), `doors.py` (96 to 100), `top.py` (103 to 107, 110), `dirt.py` (how much dirt lies on them), `roof.py` (108, 109, 112, 113), `behind_towers.py` (111 and the roof at the towers), `middle.py` and `back_tones.py` (measures only), `back.py` (83, 114, 115, 118, 203, 213), `paint.py`, `lines.py` |
| `rear_wing/` | the same way: measures, walls, windows with bars, pipes, low walls, roofs, gable |

`modeller` may divide a file further.

### 5. Roofs

The kit's `tiled_roof` is flat, and refuses corners that are more than 2 cm out of a plane. A flat slope of the nave would fail the limit of 1 cm. So a slope may get heights: a grid over the slope, between which the tiles follow smoothly.

**Tiles are measured at their mean surface.** The kit's tile has a wave 4.7 cm high, which is invented, because the scan shows none. Tried against the scan's points with the measured heights:

| Roof | Without waves | With the waves | Flat, with waves | 2 cm too low, with waves |
| --- | --- | --- | --- | --- |
| nave left | 0.62 cm | 1.45 cm | 1.53 cm | 1.69 cm |
| nave right | 0.88 cm | 1.47 cm | 1.65 cm | 1.79 cm |
| low left and right | 0.71 and 0.89 cm | 1.50 and 1.56 cm | 1.53 and 1.65 cm | 1.77 and 1.76 cm |
| upper left and right | 0.46 and 0.54 cm | 1.47 and 1.47 cm | 1.47 and 1.56 cm | 1.60 and 1.59 cm |

With the waves every roof fails, and a right one can hardly be told from a wrong one. So the builder states the mean surface of its tiles, and the check measures against that. A flat slope of the nave then has 2.31 and 1.82 cm and fails.

- *Instead:* a written reason for each roof. Lost, because it would also excuse a flat roof.
- *Instead:* a flatter wave. At half the height the medians are still 0.89 to 1.15 cm, and the approved tile would look wrong.
- *Instead:* a looser limit for roofs. Lost for the same reason as the first.
- The door this opens is closed by the build: no place of a part may lie more than 6 cm from the surface that it states. The underside of the tiles is 5 cm below it. That the tiles lie around it within 5 mm is a test of the kit.

**Fewer triangles.** The present tile has 14 places across. With 8 (0, 0.05, 0.16, 0.34, 0.52, 0.63, 0.68, 0.84) and the same three along, the pictures *belfry* and *air* look the same, and all roofs together have 598,000 triangles in place of 1,045,000. With only two along, 406,000, the light on them changes visibly, so that lost.

**Between the towers** the nave's roof goes on to the back of the gable, at y 0.84 to 0.90, with other bends than behind them.

### 6. Seams

Measured at the scan. The towers' numbers are only read.

| Seam | Measured | To do |
| --- | --- | --- |
| Side walls at the shafts | the walls end at y 4.51 (z 3) to 4.43 (z 9) on the left, 4.45 to 4.38 on the right. There x is -10.91, and 10.91, 10.96, 10.99 at z 3, 6, 9 | walls go on 20 cm into the shafts |
| Cornice and low wall at the towers | the lip is 11.20 from the middle at z 10.64 on the left, 11.27 to 11.32 at z 10.38 on the right. At the back 11.28 at z 10.77, and 11.30 at z 10.50. So the right one lies 26 cm lower, and both rise to the back | each side on its own |
| Roof at the bell chambers | left chamber at x -7.51 to -7.56, roof at z 12.47 to 12.30 from front to back. Right one at x 7.67 to 7.70, z 12.24 to 12.10 | the roof runs 5 cm into the chamber. The mortar strips (111) cover the line |
| Roof at the back of the gable | y 0.84 to 0.90, z 12.66 at x -6.5, 15.8 in the middle, 13.17 at x 5.5 | the same. Entry 30 is looked at again |
| Nave and rear wing | the back wall of the nave is at y 32.18 at the foot and 32.06 at z 11 on the left, 32.12 and 31.99 on the right, 31.86 to 31.98 in its gable | walls and roofs of the wing run 10 cm into it |
| Low roofs at that wall | left z 7.10 to 8.36, right 6.92 to 8.28 | dark gaps in the scan's mesh here are holes, not marks |
| Upper roof at that wall | z 11.94 to 13.48 left, 11.89 to 13.46 right | the slatted opening (115) stands above |
| Low roofs at the upper walls | measured in group 2 | mortar strips |
| Paving at the left rear door | in the section at y 27.0 it rises from z 1.38 at x -12 over 1.46 to 1.49 at x -11.4 to 1.555 at x -10.92, and to 1.57 at the leaves (x -10.63), whose foot is at z 1.585 | belongs to the surroundings: the rough path (172) lies about 10 cm too low there and leaves a black gap below the leaves. It has to rise to them |
| Paving at the right rear door | in the section at y 26.9 it lies at z 1.38 from the leaves (x 10.62) to x 10.9, and falls over 1.33 at x 11.1 and 1.27 at x 11.5 to 1.17 at x 12. The leaves end at z 1.385 | belongs to the surroundings, as on the left: the rough ground begins only at x 10.8 and lies 10 cm too low there, which leaves a black gap below these leaves too |
| Paving at the other side doors | left front z 1.217 to 1.28 before the step (232, foot at z 1.15). Right front, y 8.3: z 1.21 to 1.23 from x 10.6 to 11.97 | the surroundings meet these heights |
| Ledge behind the cover of the curved gable (33) | in *belfry* the scan shows it shaded, with a light edge. The front built it clean and light | belongs to the front, whose region this change does not touch. For a later step, when the user has judged the front |

**Entry 30** fails today at its hidden back, with the reason that the nave's roof is missing. With a trial roof between the towers 170 of its 291 squares were still more than 3 cm off, so the failure will probably stay. Then its reason is written new, after a look at a section. The same holds for any other reason that names the nave.

**No body is made shorter to make a check pass**, as in the towers.

### 7. Closed rooms

A roof whose edge does not reach the wall lets light in, and one sees it as a bright line in dark glass or as a dark gap. The scan cannot find it, because it has few points there. So `building.toml` records three rooms, one in the nave, one low and one high in the rear wing, and the check sends two million rays from random places in each, level or upwards, with a fixed seed. A ray that leaves is a hole.

Tried: today's closed rough church lets none out in 1.2 s for all three. An unfinished trial with open sides let out 313,000 to 834,000. A hole of 10 by 10 cm in a roof is crossed by 24 to 130 of them, a gap 1 cm wide and 1 m long in a side wall by 17 to 43.

From five rays on it is a hole. Fewer are named and not judged, because a ray can slip through the shared edge of two triangles.

### 8. What the check costs

Today's check cannot measure the finished church on this machine. Tried on a church with the front, all roofs with the present tiles and the marked sample of the red wall:

| Church | What | Time | Peak memory |
| --- | --- | --- | --- |
| 457,430 triangles, today | full check | 8 min 35 s | 5.2 GB |
| 1.95 million | nave alone, today's search | 15 min 28 s | **14.2 GB** |
| 1.95 million | nave alone, with the new search | 6 min 46 s | 4.3 GB |
| 3.3 million, more than the finished church | full check, with the new search | **21 min 53 s** | 4.9 GB |

The reports of the second and third row are equal, byte for byte.

The last row is slower than the finished church will be, because its marks were copied to places where they float some centimetres off the points, and most of the building was missing. Time for a million points, with the new search: 0.4 s on a plain wall, 2.5 on the finished front, 10 on the sample of the red wall where it belongs, 16 to 69 where the copies float. With a third of the red walls marked, the 99 million points of these two regions take about 7 minutes and the whole church about 10. That is an estimate, so task 1.3 and each group of `modeller` quote the time.

Where it went: a cell of 10 cm with many small triangles, such as a mark or a tile, has a list of all of them, and each point was measured against the whole list: 86 triangles at the median, up to 1,225. That took 72 s for a million points on the marked wall, against 0.1 s on a plain one. The lists were made for all triangles at once, which took 13.4 GB.

- **First a rough test, then the exact one:** a triangle is measured only if its surrounding ball can be nearer than what was found already. On the marked wall 85 s become 9 s for a million points.
- **The lists are made in pieces** of 200,000 triangles. 13.4 GB become 4.3.
- The tiles leave the search altogether, because their mean surface has few triangles (decision 5). In the trial 3.3 million become 2.1, and making the lists takes 13 s in place of 49.
- **Held in reserve:** lists for cells of 5 cm in place of 10 halve the time on marked walls once more, from 8.6 to 4.8 s for a million points, and take longer to make. Only if the check does not stay below 15 minutes.
- **The result stays the same**, also in its last digit. This is what the test asks for.

### 9. Budget

Measured in a trial: a side door has 18,800 triangles and its marks 14,300 more, a balcony 14,200, a window 1,400, a plain long wall in squares of 10 cm 48,600, and the sample of the red wall 190,000 on 23 m², which is far too dense for 250 m². So the cells of marks are 2 cm only where a film camera comes close, and 4 cm or more elsewhere.

| What | Limit | Made up of |
| --- | --- | --- |
| Nave | 1.4 million | roof 450,000, right wall 300,000, left wall 200,000, ten balconies 140,000, four doors 130,000, the rest 180,000 |
| Rear wing | 600,000 | roofs 190,000, walls 200,000, windows with bars and pipes 120,000, the rest 90,000 |
| Front and towers | 500,000 and 700,000, as before | |
| The whole church | **3.2 million**, in place of 1.2 | the sum. The rise comes from about 970 m² of roof with single tiles and some 900 m² of red wall |
| One build | 90 s, as before. Not met on 2026-12-28, median 109 s, and left open | the trial with 1.95 million took 28 s |
| Full check without pictures | 15 min and 10 GB, as before | table above |
| One film picture | 30 s with a graphics card, 5 min without, as before | |

### 10. Cameras

Pixels of today's six film cameras, traced through the rough church:

| Part | Best seen by | At its nearest |
| --- | --- | --- |
| Right nave wall | *right-side*, 40 % of the picture | 80 pixels for each metre |
| Nave roof | *belfry*, 10 % | 108 |
| Left nave wall | *air*, 3.5 % | 31 |
| Rear wing | *air*, 1.2 %, and its right side and back nowhere above 0.3 % | 21 |

Three are added, and each was tried: **left-side**, the mirror image of *right-side* from (-26, 34, 2.8) to (-9.5, 13, 7) with 24 mm; **back-right** from (27, 66, 5) to (2, 41, 7) and **back-left** from (-27, 64, 5) to (-3, 41, 7), both with 28 mm. The left wall then fills 40 % of a picture, and the rear wing 21 and 23 %, with 58 and 62 pixels for each metre. The six existing ones, the light and the exposure stay. For the roofs at the back `modeller` uses the comparison camera *air-back-right*.

### 11. Marks

As the front and the towers: the kit's cracks, soft tones and light paint from the first mark, no two alike, none in rows. One file of outlines for each surface. `outlines/nave-right.toml` exists and has the sample's marks between y 18.7 and 23.8, numbers 1 to 108, and those of the rear door from 201; it is completed, and existing numbers stay.

Large plain walls get fewer and larger spots of colour, not the sample's density, as `design-look.md` says.

### 12. Deliberate faults

At the end `apply` builds in five faults, one after the other. Each has to fail and be named:

1. The left nave wall is built with the mirrored measures of the right one.
2. The right slope of the nave's roof is flat.
3. The low right roof of the wing is 5 cm too low.
4. The low left roof has a hole of 10 by 10 cm behind its low wall.
5. One drain pipe of the rear wing is left out with its clamps.

A limit changes only by the rule of design 10 of the towers.

### 13. Order and owners

| Group | Owner | Why there |
| --- | --- | --- |
| 1 Tools, kit, cameras, map | `apply` | without the faster check the later groups cannot be checked |
| 2 List, seams, large shapes of both regions | `modeller` | the biggest shapes first, and the seam between nave and wing once |
| 3 Right side of the nave | `modeller` | the most visible wall, and it settles the red wall for all others |
| 4 Left side of the nave | `modeller` | takes over its manner, not its numbers |
| 5 Top and back of the nave | `modeller` | |
| 6 Lower part of the rear wing | `modeller` | |
| 7 Upper part and roofs of the rear wing | `modeller` | |
| 8 Merge of `main` with the towers | `apply` | so that the rounds see the whole church |
| 9 Seams with the finished towers, rounds | `modeller` | |
| 10 Limits, faults, whole-change check | `apply` | |

If the towers have not landed when group 7 is done, the parent decides whether group 9 starts before group 8. Then 9.1 waits, and group 8 still comes before group 10.

Each group of `modeller` goes through the table of what makes a picture look unreal, design 13 of the front in `openspec/changes/archive/2026-12-27-rebuild-front/design.md`. These regions add:

| Fault | How to find it |
| --- | --- |
| Left and right side look alike | both pictures beside each other, one mirrored |
| Ten windows are ten copies | all in a row, at 200 pixels for each metre |
| The roof is a pattern | *belfry* and *air*: single tiles in tone, slip and dirt, and the sagging line of the ridge |
| Pipes and bars float or end in the air | points and church in the same box, at 600 pixels for each metre |
| The wall is one colour, or a camouflage | *right-side* at full size beside the scan |

### 14. Tests

Tools and kit are tested as always, first failing. The regions are tested as a whole in the test of the real church, marked `blender`: every entry as often as it has places, a material for each part, and the budgets. Without Blender: left and right share no table, and the volumes fit. `test_the_empty_regions_of_the_church` fails as soon as one of the regions builds a part, so group 2 repairs it.

After each group run only `ruff`, `pyright`, the tests of the touched files and `build --twice`, as the user settled. The full gates run once, in the pre-push hook, because the user cut the testing on 2026-12-28.

### 15. Settled while building

**An exception to the check of task 5.1.** It asks for sections of the roof at y 6, 14, 22 and 30 in which the lines of scan and church lie within 2 cm of each other. They do, at the edges, the ridge and the slopes. The lower 30 to 50 cm of the outer faces of the low walls (105) do not: there the scan's line lies further in.

| Section | Left, scan further in by | Right |
| --- | --- | --- |
| y 6 | 4.6 cm | 5 cm |
| y 14 | 5 cm | 5 cm |
| y 22 | 3 cm | 4.6 cm |
| y 30 | 3 cm | 4 cm |

Only the scanner in the air saw that strip, from steeply above. The one on the ground did not, because the cornice hides it: the step lies exactly at its line of sight. Where both saw a face they differ by the same amount, as on the left wall behind the tree at y 14, where the air alone puts the whole height 4.5 cm further in, while the face beside it, seen from the ground too, fits within 5 mm. So the step is a difference between two scanners and not a groove in the wall, and the face stays where both saw it. Decided by the parent on 2026-12-28.

**Found in the pictures of group 5, and done later:**

| What | Where |
| --- | --- |
| Low walls, outside: in the scan the upper part of the panels is mostly light, and the lower part above the moulding an almost closed dark band with an uneven upper edge. The church has dark runs over the full height | done at the start of group 7, because the low walls of the wing use the same recipe. The dark share was measured by the height on both sides of the nave, and again on the wing |
| Tiles with growth: in the scan the dark patches are short and blocky, often one tile wide and one or two rows deep, and gather in some areas. The church has thin long dashes, spread evenly. The amount is right | done in group 7, because the roofs of the wing use the same recipe: single dark tiles, alone or two or three together, as many as the scan has in each part of each slope (`dark` of `tiled_roof`) |
| The rows of the tiles in *belfry* are fainter than in the scan | stays |

**What the check of the places proves.** An entry has to lie where its box in `parts.toml` is. The boxes of the things of group 6, the lower part of the rear wing, were taken from the built parts. So for them that check says nothing about the position, and only the distances to the scan's points do. The boxes of group 7 come from the scan's points on the sides that can be seen. Their hidden sides, such as the back of a frame, are those of the built part, and the notes in the list say so.

**The scanner in the air is 10 cm off at the back.** At the back end of the rear wing its points lie about 10 cm too far to the front. The ground saw four of the same things: the back wall, the lip of the cover on its gable, the back of the piece with the scrolls, and the edges of the upper windows on the left. In x and z both agree. This is how it was built:

| What | Where it stands |
| --- | --- |
| What the ground saw | where the ground has it |
| The cover of the gable, the scrolls and the block under the cross: their thickness is known from the air alone | their backs where the ground has them, the rest behind them in the thickness that the air gives |
| The upper windows and pipes on the left | moved back by what their edges showed, 5 to 15 cm |
| The side of the low back walls to the roof, the mortar before them, and all tiles | in the points of the air, because nothing fixed is beside them. So these walls are 25 cm thick, and in the air's points alone they would be 15 |

Many small surfaces there fail the check of thinly scanned surfaces for this reason. `reasons.toml` names for each of them how many of its points fit when they are moved back by 10 cm.

**The sections of task 7.1.** At y 34, 40 and 46, 97, 99 and 98 of 100 points within 30 cm of the church lie within 2 cm of it. The lines are further apart in these places:

| Place | Why |
| --- | --- |
| The pipe on the right low roof at y 46, 2 to 4 cm | In the points of the air a thin pipe is a wide, low bump over the tiles. It lies on their rolls and cannot lie lower |
| The foot of the low walls behind the cornices and over the gutters, 2 to 6 cm | Only the air saw these corners, and its points round them off |
| Something 9 cm high on the left cornice at y 46 | A bird, which was left out |

By its wording the task asks for 2 cm everywhere. The parent decided on 2026-12-28 that it counts as met with these three places, as for task 5.1. No limit changes.

## Risks / Trade-offs

- [The two changes drift apart in look] → both use the approved kit and the same table of faults, and group 9 looks at front, towers and nave in one picture.
- [Conflicts at the merge] → design 3, and new things in new files. The parent hears of every need to touch a file of the other change before it happens.
- [The user judges the front later and wants another look] → accepted with the amendment. Materials have one home, so most of it is one repair.
- [The left wall is half invented] → its shape is measured, and each invented mark is marked and listed.
- [The full check takes longer than 15 minutes] → the reserve of design 8, and a look at which wall is slow. A slow wall is mostly one that lies off the points. The limit is not raised.
- [Marks eat the budget] → coarser cells away from the cameras, and the triangles of each part in every report.
- [A stated mean surface hides a wrong roof] → the build measures the distance to what is built, and faults 2 and 3 prove it.
- [The thin upper right wall of the wing fails the limit] → 7.4 mm with places every metre, so it passes, but not by much. If it fails, a section first, then a reason.
- [Two regions in one change are much for one session] → groups are cut by wall, and a group may stop after a finished task with everything committed.
- [CI proves none of this] → the pull request says so.
