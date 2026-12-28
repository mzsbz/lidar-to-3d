# Design: blueprint and checks

The rules of the blueprint, the parts list, the checks and the page on which the user reviews them. Settled with the user on 2026-12-25. How the code does it belongs to the change that builds it. The structure is in [map.md](../../../architecture/church-rebuild.md).

## Where the church stands

**Height zero is the forecourt at the foot of the steps**, not the platform in front of the door. The map puts the origin on the ground, and the tower of the trial stood at the same height. The rest of the frame is in [map.md](../../../architecture/church-rebuild.md#kinds-of-thing).

## The parts list

1. **It names everything the scan shows**, small things included. It is written before a region is modelled, and ticked off afterwards.
2. **Each entry has** a number, a name, its region, *build* or *leave out*, how clearly the scan shows it (*seen*, *partly seen* or *invented*), and where it is. Repeated things, such as the side windows, are one entry with a count.
3. **Numbers never change or get reused**, so that the user can say "12 is wrong".
4. **Left-out things are on the list too**, such as the car, so that the user can see that they were not overlooked.
5. **The user looks for what is missing or wrong.** Nothing is modelled in detail before that.

## What the user reviews

1. **One web page**, made by a command, with its pictures beside it. It opens from disk without a server and without the internet, and works on a phone.
2. **It shows** straight-on pictures of the church with the numbers marked on them, the parts list as a table, the scan and the rebuild side by side in the same view, and the result of the checks with every exception and its reason.
3. **The same files can be published as a private artifact**, on which the user can leave comments. Claude does that in a session; the program never sends anything anywhere. The church's scan is public. The page credits its makers.
4. **The Blender file** is there for a closer look.

## When a surface counts as thinly scanned

The surface is divided into squares of 20 cm, and the points of the scan at full detail are counted in each:

| Points in the square | How it is treated |
| --- | --- |
| 100 or more | Trusted: distance to the nearest surface |
| 20 to 99 | Thin: distance measured in the direction the surface faces, so straight up and down for a ledge |
| Under 20 | Not measured. The part is *partly seen* or *invented*, and is shown to the user |

## When something has to be fixed

| What | Limit |
| --- | --- |
| Each region | Median distance at most 1 cm, and at least 85 % of the points within 2 cm |
| Each built thing that is *seen* or *partly seen*, from 100 points on | Median distance at most 1 cm, over the points that are nearest to it |
| Each thin surface of five squares or more | At most half of its squares more than 3 cm off |
| Each entry of the parts list to be built | It is there, in the right place, as often as the list says |

**A thin surface** is made of the thin squares of one entry that face the same way. One of fewer than five squares is listed with its result, but does not have to be fixed or explained.

**The right place** means that the middle of the thing is at most 10 cm from the middle of its place on the list, along each axis. Each side's length may differ by 10 cm or 10 %, whichever is more. A single entry may allow more, such as a new tree.

**What fails is fixed or gets a written reason**, such as a hole or a tree in the scan. The user sees the reasons. The rough shapes of the skeleton are not expected to meet these limits; the checks run on them and report.

## Where the numbers come from

Measured on 2026-12-25 on the towers of [the tower test](2026-12-25-tower-test.md), with 7.4 million points.

- **The limits for regions:** both towers built with the blueprint pass, with medians of 0.6 and 0.7 cm at best fit and 90 and 86 % within 2 cm. The tower built from pictures alone fails, with 1.6 cm and 58 %.
- **100 points:** on the better tower, 336 of 3,200 squares with 20 to 99 points were more than 5 cm off, but only 26 of 7,098 squares with 100 or more.
- **The direction matters.** On the ledge at the foot of the belfry, the distance to the nearest surface hardly told the good ledge from the bad one: a median of 1.7 against 2.1 cm. Measured straight up and down, 37 of 119 squares of the good one were more than 3 cm off, and 117 of 119 of the bad one.
- **10 cm for the right place:** a bell of the trial hung about 47 cm too far forward. Up to 23 cm of that may come from its whole tower, so at least 24 cm were its own error, and 10 cm catches that too. Less would be hard to keep, because the scan's edges are ragged and the places on the list are measured on them. How ragged was not measured, so 10 cm is a judgment.

**One tower is a small basis.** The limits are looked at again after the front is built.

## Played through

| Case | Result |
| --- | --- |
| The lightning conductor is left out | The parts list reports it missing. The distance would not |
| A ledge curves up towards the wall | The thin surface fails: 98 % of its squares are off |
| A bell hangs half a metre too far forward | It is there, but not in the right place |
| A tree hides part of a side wall | Too few points or points of the tree. The exception is listed with that reason |
| The agent invents a mortar joint | Marked *invented* and shown to the user |
| The scan has a hole in the roof | Not measured. The roof is *partly seen* there |
| A side window is forgotten | The count is wrong, so the entry fails |

## Left to other sittings

- **Look:** materials, wear, light and cameras of the fixed pictures.
- **Each region:** what is invented where the scan shows nothing.

## Entries

**2026-12-25, from planning the skeleton.** Agreed with the user.

- **Only thin surfaces of five squares or more have to be fixed or explained.** Before, every one had to. On the better tower of the trial 79 of 382 thin surfaces failed, but only 25 of the 116 with five squares or more. The small ones would have asked for many reasons that say little about the church. They stay in the report and on the page, so that nothing is hidden. How many of the failures are real mistakes was not examined.
- **The right place is 10 cm along each axis**, and single entries may allow more. Before, there was no number. The limit for the length of the sides was added by the plan and was not put to the user separately.
- **Height zero is the forecourt at the foot of the steps.** Before, the map only said "on the ground".

**2026-12-26, from the user's review.** The page changed, the checks did not.

- **The page shows one step at a time.** The first one was a single long document, in which the user could not find their way.
- **It asks and keeps the answers.** An entry can have a question with a recommendation, and entries, regions and the whole list can be judged on the page. Before, the user was to leave comments on the artifact.
- **After a correction it begins with what changed**, so that the user does not go through the whole list again.

**2026-12-27, after the front was built: the limits stay.** The plan of the front allowed a change only if a correct surface failed a limit, or if one of four faults that were built in on purpose passed the check. Neither happened.

The full check of the church with the finished front took 8 min 35 s and 5.2 GB of memory. The front has 6,300,280 points:

| Points of the front | Median | Within 2 cm |
| --- | --- | --- |
| All of them (limits: 1 cm, 85 %) | 0.10 cm | 96.0 % |
| Outside the place of entry 1, the wall: 3.3 million | 0.19 cm | 93.8 % |
| In the place of the wall: 3.0 million | 0.06 cm | 98.3 % |

So the wall, which has half of the points, does not hide a bad rest. All 36 entries are in the right place: the middle of a thing is at most 9.3 cm off (steps) and mostly under 5 cm.

| Fault built in | What failed |
| --- | --- |
| The wall flat at y 0.01 | The region: 82.1 % within 2 cm. Also the side faces of the window frames (19), 51 of 89 squares |
| The top of the cornice 5 cm too high | Entry 29: its height on the list, and its upper side with 185 of 189 squares. The region still had 96 % |
| The middle window 15 cm to the side | Entries 19 and 20: 15 cm too far to the right. The region still had 96 % |
| One hook left out | Entry 24: nothing at one of five places. The region still had 96 % |

- **The flat wall fails by 3 points only, and its median of 0.4 cm passes.** The share of 85 % catches it and must not be loosened. The limit for the median catches nothing here that the share does not.
- **Small faults are found by the parts list and the thin surfaces, never by the distance of a region.** That is why the check has all of them.
- **110 thin surfaces of five squares or more were judged, and 100 pass.** Ten fail, all of them hidden: backs, edges inside frames, and faces inside the masonry. Their reasons are in `reasons.toml`. A measurement of the points that are off and three sections agree with them: the points lie inside the masonry, in the open door or on the roof of the nave. No limit can tell such points from a wrong surface, so a written reason is the right answer and not a looser limit.
- **The closest that pass** have 48, 46 and 44 % of their squares off (215 facing back, 16 up, 30 front). They are partly hidden as well. The limit is 50 %.

**2026-12-27, from planning the towers and making their tools: every thing has its own distance.** The limits of a region are measured over millions of points, and both spires together have 0.8 % of the towers' points. Turned, too low or copied from the other tower, a spire would cost the region less than one point of its 85 %, and the parts list allows 10 cm. Such a fault passes and must not, which is the case in which the plan of the front allows a new limit.

Tried while planning, on the scan's points of the spires against eight planes, which is what a correct model would have:

| Spire | Median, left and right tower | Share within 2 cm |
| --- | --- | --- |
| correct | 0.64 and 0.60 cm | 79 and 81 % |
| 5 cm too low | 1.36 and 1.42 cm | 70 and 72 % |
| 10 cm too low | 2.51 and 2.52 cm | 25 and 27 % |
| turned by 22.5 degrees | 2.64 and 2.53 cm | 39 and 41 % |
| the left one copied to the right | 1.29 cm | 63 % |

- **The limit is a median of 1 cm**, as for a region, over the points for which the thing is the nearest surface. It holds for each *seen* or *partly seen* thing with at least 100 points. One with fewer is listed and not judged, and so is an invented one.
- **The share within 2 cm is shown and not judged.** A correct spire has 79 %, which a limit of 85 % would refuse.
- **On the finished front** it finds one of 62 things, the left leaf of the main door with 1.35 cm. The leaf stood open and is built closed, so entry 13 has a reason. The next highest are the loose edge of the gable's moulding (32) with 0.71 cm and the plate with the year (17) with 0.69 cm. Nine things have too few points: the three spouts, the five hooks and one crack.
- **What has hardly any points of its own**, such as a lightning conductor, is still found only by the parts list.

**2026-12-27, after the towers were built: the limits stay.** The plan of the towers allowed a change only if a correct surface failed a limit, or if one of five faults that were built in on purpose passed the check. No fault passed. Correct surfaces do fail, but no looser limit would let them through and still find a fault, so they have written reasons.

The full check of the church with front and towers took 11 min 40 s without pictures and 6.4 GB of memory, while other programs ran beside it. The limits are 15 minutes and 10 GB. One build took 108 s, more than the 90 s that the plan allows. Almost half of it went into working out the same corners of the towers again for every column of stones. Now each is worked out once, a build takes 62 s, and the church is the same to the last number.

| Region | Median | Within 2 cm |
| --- | --- | --- |
| Towers, 15,485,772 points (limits: 1 cm, 85 %) | 0.07 cm | 96.3 % |
| Front, 6,300,280 points | 0.10 cm | 97.1 % |
| Nave, rear wing and surroundings, still rough and not judged | 2.39, 1.70 and 1.28 cm | 41, 55 and 66 % |

| Fault built in | What failed, and what the region says |
| --- | --- |
| The right tower with the measures of the left one, moved to its axis and 25 cm lower | The region: 62.1 % within 2 cm, though its median of 0.21 cm passes. Also 41 things, among them the shaft with 7.29 cm and the spire with 1.50 cm |
| The left spire turned by 22.5 degrees | The left spire (61): median 2.64 cm. Its front as a thin surface: 24 of 43 squares. The region still had 96.1 % |
| The right spire 10 cm too low, with ball and rod | The right spire (61) with 2.48 cm and its ball (62) with 2.81 cm. Entries 61, 62 and 63 on the list: 12 to 14 cm too low. The region still had 95.9 % |
| The left conductor left out | Entry 73: nothing at any of its four places. No distance failed, and the region still had 96.2 % |
| The rear bell of the right tower left out | Entry 65: nothing at one of two places. Also the wood above it (68) with 6.03 cm, because the points of the bell then count for it. The region still had 96.3 % |

- **The limit for each thing earns its place.** Only it and one thin surface find the turned spire. The parts list does not, because the spire is where it should be. On the finished church the two spires have 0.31 and 0.27 cm, so the limit of 1 cm lies well between right and wrong.
- **What is thin is found by the parts list alone**, as the missing conductor shows.
- **Of 124 judged things of the towers 17 fail, each with a reason.** These are the conductors and their clamps (73 to 75), beams and posts that only points from the air show (216, 218), one corner of stones (51), a clapper beside a second lump (66) and a vane that turned between the scans (222). The three clamps fail only until the nave stands. The ten worst have medians from 9.96 down to 3.00 cm.
- **Of 152 judged thin surfaces of the towers 25 fail, each with a reason.** They are hidden edges inside the masonry, or places that only points from the air show. Those lie 4 to 14 cm too far back at both towers. Nineteen sections through the failing places agree with the reasons.
- **The closest that pass:** the opening of the right bell chamber towards the nave (52) with a median of 0.995 cm, the board on the roof (221) and the left vane (222) with 0.95 cm. Of the thin surfaces the backs of the drums (58) with 52 of 105 squares off. All of them are places where points from the air count.

**2026-12-27, from planning the nave and making its tools: a mean surface for tiles, closed rooms, and a quicker search.** No limit changed.

*Roofs are measured at the mean surface of their tiles.* The wave of a tile is 4.7 cm high and invented, because the scan shows none. Tried on the scan's points with the measured heights of the roofs:

| Roof | Without waves | With the waves | 2 cm too low, with the waves |
| --- | --- | --- | --- |
| nave, left and right | 0.62 and 0.88 cm | 1.45 and 1.47 cm | 1.69 and 1.79 cm |
| low roofs of the rear wing | 0.71 and 0.89 cm | 1.50 and 1.56 cm | 1.77 and 1.76 cm |
| upper roofs of the rear wing | 0.46 and 0.54 cm | 1.47 and 1.47 cm | 1.60 and 1.59 cm |

- With the waves every right roof fails, and a wrong one is hardly worse. At the mean surface the limit of 1 cm holds, and a flat slope of the nave fails with 2.31 and 1.82 cm.
- A written reason for each roof lost, because it would excuse a wrong roof too. So did a looser limit, and a flatter wave, which would look wrong and still have 0.89 to 1.15 cm.
- **A part cannot excuse itself with it:** the build stops when a place of the part lies more than 6 cm from the mean surface that it states. The underside of the tiles is 5 cm below theirs. That the tiles lie around it within 5 mm is a test of the kit.
- The other direction is not checked: a mean surface may be larger than its part. It would then catch points of its neighbours, which shows in their distance and not as an error.

*No light may fall into a closed room.* From random places in each recorded room 2 million rays go level or upwards. From five that leave on it is a hole; fewer are named and not judged, because a ray can slip through the shared edge of two triangles.

- A hole of 10 by 10 cm in a roof lets out 24 to 130 rays, and an unfinished church with open sides 313,000 to 834,000. The closed rough church lets out none.
- **What it does not find:** a narrow gap below the eaves of a large room. Measured on a hall of the size of the nave with a gap 1 m long: 2 cm lets out 1 ray past a wall 10 cm thick and none past a thicker one; 5 cm lets out 26 past 10 cm, 10 past 30 cm and 2 past 80 cm; 10 cm lets out 98, 33 and 15. With a room that ends 1 m below the eaves it is 60 % of that or less, so the rooms of the church reach up to them.

*The search measures only what can be nearest.* A cell of 10 cm in a marked wall has hundreds of small triangles, and each point was measured against all of them. Now a ball around each one says first whether it can be near enough, and the lists are made for 200,000 triangles at a time. The report is the same, byte for byte. The full check of the church with the finished front took 8 min 59 s and 5.3 GB before and 7 min 48 s and 4.0 GB after. In the plan's trial with 1.95 million triangles it was 15 min 28 s and 14.2 GB before, and 6 min 46 s and 4.3 GB after. The limit for the finished church is 15 minutes and 10 GB.

**2026-12-28, after the nave and the rear wing were built: the limits stay, and one of them is not met.** None of five faults that were built in on purpose passed, and correct surfaces that fail have written reasons.

The full check of the whole church took 14 min 51 s and 4.3 GB of memory without pictures. The limits are 15 minutes and 10 GB, so the time is met by 9 s only. On the same day it took 13 min 58 s once, with the same results. Of 2,752,428 triangles the nave has 1,185,064 and the rear wing 593,616, below their limits of 1.4 million and 600,000. A film picture takes 12 to 21 s, with a limit of 30.

**One build is allowed 90 s and does not hold that.** Three builds of the final church took 109, 109 and 112 s. Earlier that day three builds took 88 to 89 s, when the machine ran everything faster: the code from before took 111 to 114 s then and 132 later. The backs of the long walls are now laid anew from their rim, which took about a fifth off. Of what is left, the materials' nodes take about 17 s. With four processors in place of 16 a build took 94 s where it took 108, and the church was the same, because Blender's threads wait for each other. That is not built in. The limit stays, and this is an open point.

| Region | Median | Within 2 cm |
| --- | --- | --- |
| Nave, 73,702,966 points (limits: 1 cm, 85 %) | 0.12 cm | 98.8 % |
| Rear wing, 24,086,696 points | 0.14 cm | 97.4 % |
| Towers | 0.07 cm | 97.6 % |
| Front | 0.10 cm | 97.2 % |

| Fault built in | What failed, and what the region says |
| --- | --- |
| The left wall of the nave with the measures of the right one | The region: 80 % within 2 cm, though its median of 0.2 cm passes. The wall (81) with 2.40 cm in place of 0.11, its stripes (86) and nails (117), and 150 of 291 squares of its face |
| The right slope of the nave's roof flat | The roof (108) with 2.58 cm in place of 0.73. The room of the nave: 14 rays leave beside the ridge. The region still had 98 % |
| The low right roof of the wing 5 cm too low | The roof (141) with 4.57 cm in place of 0.68, and the mortar beside it (143) with 1.05. The region still had 97 % |
| A hole of 10 by 10 cm in the low left roof | Only the room: 12 rays leave, at the hole. The region still had 97 % |
| One drain pipe of the wing left out, with its clamps | Only the parts list: nothing at place 2 of 8 of entry 134, nor at places 4 to 6 of 24 of entry 135. The region still had 97 % |

The faults were tried on the church before its last repair, which changed only hidden backs of two walls of the wing.

- **Each kind of check earns its place.** The region alone finds only the first fault. The hole is found by the rooms alone and the pipe by the list alone.
- **The hole is near the border.** Holes that were tried in the plan let out 24 to 130 rays, this one 12, and five make a hole. A much smaller one would pass.
- **28 things of the two regions fail, each with a reason.** They are gutters, mortar, pipes and black bands that only the air saw, and thin wire. The highest median that passes is that of the third upper window on the right (132) with 0.98 cm.

**2026-12-28, from planning the surroundings and making their tools: a reason can end, and the ground is a table of heights.** No limit changed.

*A reason for a distance can say how far it reaches.* On a lawn the points lie on blades and between them, so the right lawn, the bank and the path above it cannot come within 1 cm: measured against a table of heights they have medians of 10.9, 14.9 and 23.8 mm. A reason as before would excuse a lawn at any height. Now it can name the largest median that it excuses, and above that the failure is open. A number of 1 cm or less is refused, because that is no failure.

- Tried on a small thing: with a reason that reaches to 2.5 cm a median of 1.8 cm passes, and one of 10 cm fails and says that the reason does not reach that far.
- *Partly seen* lost, because it is judged all the same. *Invented* lost, because it would be untrue. A looser limit lost, because it would hold for every other thing too.

*The ground is measured every 50 cm* by `rebuild heights`, without the points of left-out things. Places with too few points stay empty. The medians of the distance between the scan's points and the table:

| Ground | Median |
| --- | --- |
| Forecourt | 1.9 mm |
| Beside the church, left and right | 3.6 and 2.8 mm |
| Behind it | 3.0 mm |
| Left and right lawn | 7.2 and 10.9 mm |
| Bank, and the path above it | 14.9 and 23.8 mm |

- Every 25 cm follows noise, and every metre leaves the raised paths at 4.4 to 8.6 mm. A few planes lost with 13 to 16 mm, even one every 2 m.
- Inside the edge at which the ground ends, 8.5 % of its squares of 20 cm have fewer than 20 points, and 1.1 % have none. These places are filled smoothly from beside.

*The time of the full check* has 9 s left, and the ground comes on top. It is measured once, in the full check of the surroundings. If it takes more than 15 minutes, that is reported and added to #67, and the limit stays.

**2026-12-29, after the surroundings were built: the limits stay, and the full check does not meet its time.** With the finished ground it ends without an open failure.

| What | Measured | Limit |
| --- | --- | --- |
| Triangles of the surroundings, grass included | 517,366, of which 210,817 are grass | 800,000 |
| Triangles of the church without them | 2,750,532 | 3,200,000 |
| Build of the surroundings | 19.3 s | 20 s |
| Build of the church without them | 80.5 s: front 9.9, towers 24.3, nave 23.5, rear wing 18.1, and 4.7 for the rest | 90 s |
| `church.blend` | 128.7 MB | 130 MB |
| Full check without pictures | **18 min 3 s and 18 min 21 s** | 15 min |
| Memory of the full check | 4.6 GB | 10 GB |

- **The time of the check is over its limit by more than 3 minutes.** With rough ground it was 14 min 51 s. It is added to #67, and nothing was made faster or looser for it here.
- **The 80.5 s are not proof that a build now holds its limit.** They are the seconds that the build script counts for itself, without Blender's start and what the command does before and after. The 109 s of the day before are not split up like this, and the machine's speed changes from day to day. That stays an open point in #67.
- **Build time and file size of the surroundings are close to their limits.** Triangles are not.
- The time of a film picture was not measured again.

| Region | Median | Within 2 cm |
| --- | --- | --- |
| Surroundings, 40,962,116 points (limits: 1 cm, 85 %) | 0.26 cm | 95.6 % |
| Nave | 0.12 cm | 99.0 % |
| Rear wing | 0.14 cm | 98.3 % |
| Towers | 0.07 cm | 97.6 % |
| Front | 0.10 cm | 97.3 % |

**Reasons that end** are used for five entries. The medians are those of the last check:

| Entry | Median | Reaches to |
| --- | --- | --- |
| Bank, right part (182). The other two parts have 1.34 and 1.31 cm | 3.84 cm | 4 cm |
| Rim of the bank (183) | 1.97 cm | 2.4 cm |
| Right stairs (185) | 4.26 cm | 5 cm |
| Path above the bank (187) | 2.87 cm | 3.3 cm |
| Square of concrete (188) | 1.34 cm | 1.6 cm |

- **The right lawn needs none.** The plan allowed it 2.5 cm, and it stays within 1 cm.
- **What was found late:** the underside of the front's steps (6). The check judges a surface from five squares on. With rough ground two counted there, and since the finished ground ends below the steps it is five. Nobody sees that side, and it has a reason now.
- **No fault was built in on purpose** for this region, as planned. That a lawn 10 cm too low is found under its grass is a test with a small made-up lawn.
