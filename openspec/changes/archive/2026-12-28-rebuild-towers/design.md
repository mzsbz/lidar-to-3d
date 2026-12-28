# Design

## Context

See proposal.md for the reasons. The change follows the arc's [map](../../../../docs/architecture/church-rebuild.md), [design-look.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md), [design-blueprint-and-checks.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-blueprint-and-checks.md) and what [the front](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/2026-12-27-front.md) decided. It fills the region **towers** and asks the volumes, the kit and the shared tools for something. The map fits. No amendment is needed.

The numbers below were measured while planning, on 2026-12-27, with throwaway scripts outside the repository. Pictures are in `out/church/plan-towers/` of the worktree. They are a start for `modeller` and not a substitute for its own measurements.

| What | Found |
| --- | --- |
| Points | left tower 9.1 million, right tower 6.4 million. Of these 75 to 78 % lie below z 11.7, 14 to 16 % at the bell chambers and 0.7 to 0.9 % above z 22, about 60,000 on each spire |
| Walls | each face is a plane within 1 cm for 91 to 99 % of the points of a shaft, but every face has its own lean. As upright planes only 31 to 37 % of the points lie within 2 cm on three of the four faces that were measured |
| Lean of the shafts, in mm for each metre up | left tower: front -14.7, left side -0.9. Right tower: front -13.1, right side **+17.7**, so it leans outwards |
| Lean of the bell chambers | left: front -21.2, left side -8.2, back -12.8, nave side about 0. Right: front -20.0, right side **+25.3**, back -4.9, nave side +11.9 |
| Spires | eight-sided. Half width falls by 0.254 for each metre up, on both. Axis at mid height: left x -9.52, y 1.91, leaning -3 and -11 mm/m; right x 9.80, y 1.94, leaning **+22** and -12 mm/m |
| Unevenness of the shafts | 2 to 3 mm, in level waves. There is no upright line on them (decision 3) |
| Inside the bell chambers | of 216 squares of 20 cm on each inner wall 13 to 53 have 20 points or more, of 144 on each ceiling 39 and 40, of 144 on the floors 10 and 0 |
| Today's rough towers | median 3.4 cm, 31 % within 2 cm |

## Goals / Non-Goals

**Goals:**

- Front and towers look like one building, by the same standard, in all six film cameras.
- A tower that copies the other, a wrong spire and a missing iron are found by the check and not by luck.

**Non-Goals:**

- Finishing the nave or its roof where it meets the towers. The towers go on inside it.
- An inside behind the round windows. Only the bell chambers have one, because one can see through them.

## Decisions

### 1. No stop for the user

As for the front. `modeller` decides by the scan and the agreed design, and the last group writes the decisions into a dated document. The user is asked only for a real surprise that changes the plan or cannot be undone. Decided in planning, in their place:

| Question | Decision | Reason |
| --- | --- | --- |
| Corner stones (51), painted or raised | painted, as a body 1 mm thick like the blue fields of the front | at the front of the bell chambers blue and white differ by -0.7 to +3.2 mm in the median and change sign with the height. White alone varies by 2 mm. Run 2 of the test raised them by 7 mm, which was invented |
| Joints between these stones | dark level lines where the scan shows them, clearly on the lower stones of the right tower | seen in colour, without depth |
| Colour of the foot of the bell chambers (50) | white, somewhat dirty. So 215 stays white | in photos from the ground it is white. The photos from the air have a blue cast: red to blue is 0.86 to 0.89 on the band, 0.83 to 0.88 on walls that are known to be white, and 0.76 to 0.79 on known blue ones |
| Things on the bell beams (72) | bent sheets or thin boards, not wires | they are surfaces 15 to 60 cm wide, wavy by 3 to 5 cm. At the right tower one lies at y 2.45 to 2.70, x 9.12 to 9.74 |
| Rear yoke of the right tower (67, fourth place) | probably one of these sheets | its place is y 2.40 to 2.72, and the axis of the rear bell is at y 2.29. Its points are the same surface as above |
| Floor of the bell chambers | plain rough cement, *invented* | next to no points |

Decisions on 50, 51, 67 and 72 are confirmed or corrected by `modeller` with the new view of the points (tasks 2.2 and 4.1), and then the entries say so. If 67 has only three yokes, its fourth place moves to 72.

### 2. Two towers, one set of scripts, two sets of numbers

`rebuild/church/towers/` has one file for each kind of part, and each builds a tower from a set of measures. `left.py` and `right.py` hold those measures and nothing else: every number of a tower that is not shared in the volumes. A test compares both sets: no table of three numbers or more is the same in both.

| File | Entries |
| --- | --- |
| `left.py`, `right.py` | measures only |
| `shaft.py` | 39 to 46 |
| `cornice.py` | 47, 48 |
| `belfry.py` | 49 to 55 |
| `bells.py` | 64 to 70, 72 |
| `crown.py` | 56 to 63 |
| `irons.py` | 73 to 78, 211 |
| `lines.py` | scored lines, tones, joints |

`modeller` may divide a file further. The left measures may start from `run_2/scripts/build.py` of the tower test, in `out/tower-test/` of the main checkout, **read only**. Its profiles are good; its lean is one number for the whole tower, and its corner stones and irons are partly invented. A profile that both towers show is still measured twice, because the right tower was built or repaired by other hands: its cornice falls to the right and its walls spread.

*Instead:* one tower after the other. Lost, because a finished left tower invites a copy, and because what both need would be written twice. The order is by height (decision 11), and each report shows the numbers of both towers side by side.

### 3. What is on the tower and what is only in the scan

These were looked at while planning. None of them is modelled:

| What one sees | What it is |
| --- | --- |
| A dotted white line upright below the right panel, in *main* | the lamp post on the forecourt at x 15.25, y -10. The line of sight goes through its points |
| Upright gaps on the plinths, at x 8.85, 9.38 to 9.70, 10.25, 11.6 and about -9.7 | shadows of poles and railings, which the laser could not see past |
| Upright strips at the panels | the sides of the sunk panels, without points where they face away from the scanner |
| A slanting dark line on the right side of the right tower, z 5 to 6 | the shadow of an overhead cable (197) |
| Straight borders between lighter and darker paint | borders between photos |
| Dark hands and branches low on the left side | shadows of leaves |
| Dark patches behind the cornices and in the bell chambers | holes, through which something behind is seen. On the front the rust-red one was the tiles of the nave |
| On the backs and nave sides below about z 15 a face that swells by 4 to 7 cm towards the nave | an error of the few points from the air. It is mirrored on both towers |
| A dark upright strip with slanting branches on the back of the bell chamber | the shadow of the conductor and its clamp (decision 7) |

The rule from the front stays: in doubt a mark is not copied.

### 4. The scan's own points (#50)

`view --points` draws the scan's points. The mesh rounds off or drops whatever is thinner than a few centimetres, and that is most of the irons.

- **How it works:** cube by cube (`Points.each_cube`), with a depth for each pixel, so that the nearest point wins and only one cube is in memory. Each point is a square of 6 mm, and at least one pixel. The trial drew a clamp at 600 pixels for each metre with 39,204 points in 0.1 s, both fronts of the towers in about 1 s, and the whole front with 21 million points in 3.8 s. It needs neither Blender nor a GPU.
- **Without points: magenta.** The trial began with a white ground, and a gap in the wall then looked like a white conductor. No wall of the church is magenta.
- **What a gap means** goes into `rebuild/README.md`: something in front kept the laser away. The gap is a shadow, so it lies beside the thing, on the side away from the scanner. Several scanner places give several gaps.
- It is an option of `view`, not a command of its own, because box, side, scale and target are the same. `--of rebuild` and `--grey` are refused with it.

*Instead:* thicker dots by distance or a picture in perspective. Not needed for measuring.

### 5. Every thing has its own distance

The limits for a region are measured over millions of points, and three quarters of the towers' lie on the shafts. So this change adds a limit now, and does not wait for the last group. The reason is the one that design 10 of the front allows: faults pass that must not.

Tried on the scan's points of the spires against eight planes, which is what a correct model would have:

| Spire | Median, left and right tower | Share within 2 cm |
| --- | --- | --- |
| correct | 0.64 and 0.60 cm | 79 and 81 % |
| 5 cm too low | 1.36 and 1.42 cm | 70 and 72 % |
| 10 cm too low | 2.51 and 2.52 cm | 25 and 27 % |
| turned by 22.5 degrees | 2.64 and 2.53 cm | 39 and 41 % |
| the left one copied to the right | 1.29 cm | 63 % |

The region would lose less than one point of its 85 %. The parts list allows 10 cm. So nothing would fail today.

- **The limit:** the median of each *seen* or *partly seen* thing is at most 1 cm, from 100 points on. It is the region's median, so there is no new number to defend.
- **The share is not judged.** A correct spire has 79 %, and the frame of the main door 82.5 %, because the open leaves stand beside it.
- **On the finished front** 62 things have points. One of them would fail, the left leaf of the main door with 1.35 cm: it stood open and is built closed. It gets a reason. The next highest is 0.69 cm.
- The points are counted already for the squares, by the same fixed rule, so it costs nothing.

*Instead:* a limit for each height. Lost, because it says less about what is wrong. *Instead:* lower limits for the region. Lost, because the share of a spire is too small for any.

What has hardly any points of its own, such as a conductor, is caught only by the parts list. The report still lists it.

### 6. Where the towers meet their neighbours

`volumes.py` has the shared numbers. `Tower` gets a plane for each face of shaft and bell chamber, with its lean, in place of one box and one lean. The rough shapes, the zones and the tests follow.

| Seam | Now | To do |
| --- | --- | --- |
| Shaft and front wall | right inner side 7.20 at z 3 and 7.36 at z 11; left one -7.20 to -7.235 | the shaft covers the wall's end, which goes on inside |
| Plinth and blue band | -7.025 and 7.01 | stays, and the hollow curve of the band ends on it |
| Narrow moulding | 10.401 left; 10.259 to 10.200 right | goes on at the front's height and runs around the free sides |
| Large cornice | lower edge 11.140 all along the left tower; right one falls from 11.001 at x 7.5 to 10.939 at x 11.7 | inner ends return 41 and 31 cm over the front. Their undersides are seen from *door* |
| Gable and its moulding | end inside the bell chambers, at -7.556 and 7.705 | the chamber's nave side covers them, with its lean |
| Nave | the towers' backs and nave sides | shafts go on inside the rough nave to z 0.6, and nothing ends in the open at the roof |
| Platform | `platform_top` | plinths end 5 cm or more below it |
| Lines and cement beside the right tower | the front invented these lines | looked at again with the points. A file of `front/` may be corrected there, and nowhere else |

**No body is made shorter to make a check pass.** On the front some hidden bodies were shortened because single points inside the wall counted against them. That is a fault of the tool measured into the building. Here a hidden face keeps its natural depth, and a failure of that kind gets a reason in `reasons.toml`, or a finding if it comes often.

### 7. Hard shapes

| Shape | How |
| --- | --- |
| Shaft, bell chamber | one closed body each, whose four faces follow their own measured plane with small waves (`Face` of the kit), with holes for windows and openings and round edges of 3 mm or more. Not an upright box, which leaves about 65 % of the points of a leaning face more than 2 cm away |
| Sunk panels | in the same body, 5 to 6 cm deep, with a half circle at the foot and one around the window |
| Bell chamber room | the wall's thickness comes from the openings. Inner walls and ceiling are bodies of their own with rough plaster, brown and dirty. Nothing is dark by paint: light falls through all four openings |
| Cornices | profiles for each side with a mitre at the corner, lip and height measured every 40 cm as on the front. The crumbled lime is real shape |
| Gabled cornices | four slanting runs for each side, joined at the tips and corners in one mitre. The valleys of the roof behind are *partly seen* |
| Drum, spire | eight-sided rings along the measured axis, which leans, with soft corners |
| Rods | thin bodies that follow their points. The tip of the right one is bent. The rods have points of their own |
| Conductors | thin tubes that stand clear of the wall on clamps. At shaft and bell chamber the scan has only their shadow, so the way comes from the gaps seen from two scanner places, and what lies between them is *partly seen*. They go over the cornices and end in the corner at z 4.0 and 3.6 |
| Bells | turned profiles, the rear ones fitted to a quarter of their rim |

A thin wire is not made thicker so that it can be seen. The bars of the front's railings came out clean in the film pictures.

### 8. What the kit gains

- **The builders of uneven bodies move** from `front/faces.py`, `bodies.py` and `traced.py` into the kit: the class `Face`, the curve through its places, slabs, floors, layers and the putting on of marks. The front's tables of numbers stay with the front. The church does not change by this.
- **Light panes:** `round_window` takes a word for each pane, as `single_panes` does for the front's windows. Some panes on the towers are light, and some are broken or open. What the scan shows decides.
- **Crumbled lime:** a builder breaks the edge of a cornice at given places. How the break looks between them is invented, with a seed.
- Both get a sample. The approved samples stay as they are.

### 9. Marks

The kit's cracks, soft tones and light paint are used from the first mark. On the front, marks first looked drawn with a pen, cement was blotchy, and small equal dabs stood in rows. That took a whole group to repair.

One file of outlines for each surface: `left-tower-front`, `left-tower-side`, `left-belfry-front` and so on, the same for the right tower, and one for each cornice top. Backs only if a film camera sees them. Known marks: the crack below the left opening (79), the runs below the right openings (80), the brown runs on the cornice lips, the brown cement of the tops, the dark patch above the right front panel, the lilac and brown inside of the chambers.

No two marks are copies of each other, and no mark has the same place on both towers unless the scan shows it.

### 10. Limits and deliberate faults

As design 10 of the front, with the limit of decision 5 added. At the end `apply` builds in five faults, one after the other. Each has to fail and be named:

1. The right tower is built with the measures of the left one, moved to its axis and 25 cm lower.
2. The left spire is turned by 22.5 degrees.
3. The right spire is 10 cm too low, with ball and rod.
4. The left conductor is left out.
5. The rear bell of the right tower is left out.

**A limit changes only if** a correct surface fails it or one of these faults passes it, and it is never looser than what still catches them. Then code, spec and design document change together. Otherwise a dated entry says that they stay, with the numbers.

### 11. Order and owners

By height, and not one tower after the other: large shapes of both, shafts and cornices, bell chambers, everything above, marks, rounds. `apply` makes the tools first and the check of the whole at the end. The parent looks at the pictures after each group of `modeller` and gives out the next one.

**What makes it look like a photo** is the table in design 13 of the front, in `openspec/changes/archive/2026-12-27-rebuild-front/design.md`: empty surfaces, edges that are too sharp, repetition, things that float or cut, light leaks, missing contact shadows, seams. A tower adds three rows:

| Fault | How to find it |
| --- | --- |
| Both towers look alike | both in one picture from *straight-on*, one of them mirrored |
| The room behind an opening is a black hole, a lit box or closed | *belfry*, and a view through two openings |
| Thin irons float, or end in the air | the points and the church in the same box, at 600 pixels for each metre |

Each group goes through it. The last group of `modeller` works in **at most six rounds**: name the three worst faults, repair them, draw again, keep the pictures.

### 12. Budget

Measured with the rough towers divided into more triangles, on this machine with 15 GB of memory:

| Church | Full check without pictures | Peak memory | Towers alone |
| --- | --- | --- | --- |
| 457,430 triangles, today | 8 min 35 s | 5.2 GB | 1 min 38 s |
| 1.26 million, 0.8 million of them in the towers | 9 min 31 s, with other measurements beside it | 6.0 GB | 2 min 35 s |
| 2.06 million, 1.6 million in the towers | not run | 6.6 GB with the towers alone | 3 min 32 s |

The film picture *main* of today's church takes 8 s with the graphics card and 45 s without.

| What | Limit |
| --- | --- |
| Triangles of both towers together | 700,000. An estimate from the front's triangles for each square metre is 200,000 for each tower |
| Triangles of the front | 500,000, as before |
| The whole church after this change | 1.2 million |
| One build | 90 s (about 20 s today) |
| Full check without pictures | 15 min and 10 GB, as before |
| One film picture | 30 s with a graphics card and 5 min without, as before |

Run 2 of the test had 960,532 triangles for one tower, most of them where nobody sees them.

### 13. Tests

Tools and kit are tested as always, first failing. The scripts of the region are tested as a whole, in the test of the real church, marked `blender`: every entry is built as often as it has places, every part has a material, and both budgets hold. Without Blender: the two sets of measures share no table, and the volumes fit. How a tower looks is not tested. It is looked at.

`test_the_empty_regions_of_the_church` in `tests/test_rebuild_assembly.py` expects an empty region of towers and fails from group 2 on. Its repair is task 2.4, so that no group ends red.

### 14. The output folder

`out/church/` of the worktree was compared with the main checkout, where the front was approved. Blueprint, church, both reports and the film pictures are the same. Only the 16 pictures in `pictures/rebuild/` differ, from an earlier state of the front, and `page/` is from the morning before the front was built. Group 1 builds the church again, and makes these two folders new with `check` and `page`. The blueprint stays. `out/parts-before.toml` is older than the list that the user approved last, so it is written again from `dfee269`.

### 15. Where this plan was wrong

Found while building, and dated. The decisions above stay as they were written.

| Decision | What the scan shows |
| --- | --- |
| 7 and 8, the crumbled lime of the cornices, 2026-12-27 | The lips of the large cornices are whole. The mesh is ragged there, and the points from the ground, which lie within 3 mm of each other, form one unbroken edge. What is gone in a few places is the thin white layer on top of the lip. The rim is as high there as beside it, within 2 mm, so it comes as paint. It was built as real shape on the fronts at first, 12 mm lower, and made bumps in the line that one sees from the forecourt |
| 6, the cement beside the right tower, 2026-12-27 | There is none on the wall of the front. The points there have the colour of the wall, and what looked like cement in the mesh belongs to the tower's own narrow side. The scored lines on that wall are real |
| 1, the joints between the corner stones (51), 2026-12-27 | They are grooves, 8 to 10 mm wide and 1 to 2 mm deep, all around each stone and on both towers. In colour they show only here and there |
| 1, the things on the bell beams (72), 2026-12-27 | Boards and squared timbers that lie loose across the beams. Seen from below, each has the same section over its whole length within 3 mm |
| 1, the rear yoke of the right tower (67), 2026-12-27 | There are four yokes. The boards at y 2.40 to 2.70 are not one of them, as this plan says, but the yoke stands right in front of them, with its back at y 2.29 |
| 7, the conductors, 2026-12-27 | They have points of their own, not only shadows: nearly all along the bell chambers and the shafts, and in places on the spires and drums. So their way is measured there. Only over the foot of the spire, over the cornices and on the roof does nothing show them |
| the clamps (75, 211), 2026-12-27 | Seven clamps are seen, four on the left tower and three on the right one, 2 to 4 m apart, and between them the wire hangs free. So only six of the sixteen that the user agreed to are added, three on each spire and drum. The other ten would stand where the scan shows bare wire. The user is told, and can still ask for them |
| the short irons and level pieces (77, 78), 2026-12-27 | The irons are straight and round, each in a collar of plaster, and stand square to the wall. The level pieces are no irons but edges of plaster, 8 to 12 mm high, where the wall below the side openings was plastered again |
| the loose wire at the right drum (76), 2026-12-27 | There is none. It is a bubble of the mesh on the edge of the cornice. No line of points lies there from whatever side one looks, so the entry is left out |
| 3, a board on the roof of the right tower (221, new), 2026-12-27 | It was missing in the list. It lies across the trough from the drum to the back right corner. The points show its upper side and also the roof below it, so there is air between them. Only its two ends rest on the roof. The left tower has none |
| 3, weather vanes on the rods (222, new; 201 is retired), 2026-12-27 | The list left them out as "white clumps, perhaps birds" (201), and the user reviewed it so. They are vanes. Seen from above, the points of each scan position lie on one straight line that goes out from the rod: at 115 degrees on the left tower, at 80 and 102 degrees on the right one, and every line within 6 mm. Laid over each other in their own planes, the points of both towers draw one and the same outline, 5 to 41 cm from the rod and 55 cm high. Birds would not do that. What the figure shows cannot be read |
| 7, the valleys of the roofs (57), 2026-12-27 | They are no sharp valleys. Mortar fills them to round troughs, up to 35 cm deep where they meet the drum |
| 1, the paint of the bands at the foot of the bell chambers and of the curved gable (50, 215), 2026-12-27 | A paint of its own, four tenths of the way from white to the blue of the walls. On 215 the points from the ground show the highest 7 to 14 cm white. The band is built light blue up to one level instead, so that it goes on around the towers. This border is in doubt |
| 1, the joints between the corner stones (51) once more, 2026-12-27 | They were built 1 to 3 cm too low and all alike. Now each lies where the points show it. 26 of 120 can be measured, 4 to 14 mm wide and 5 to 44 % darker than the stones. The others are fainter, and how they look is invented |
| 9, the crack below the left opening (79), 2026-12-27 | It is no crack. The strip has no points and lies 12 cm further along in the second scan, so it is the shadow of something in front of the wall: a thin cord that hangs out of the opening and has a line of points of its own (223, new) |
| 9, the runs below the right openings (80), 2026-12-27 | They are no runs. Dirt lies there on two patches of plaster that stand out of the wall by 3 to 12 mm, so the patches are built as shape |
| 9, the dark patch above the right front panel, 2026-12-27 | It is the shadow of the lump of mortar (44), so it is left out |
| 9, the brown runs on the cornice lips, 2026-12-27 | They are grey, and most are on the front of the left tower, below the lip. The bare patches on the lips themselves are loose points from the air in front of them. The points from the ground are clean and white there |
| 9, one file of outlines for each surface, 2026-12-27 | Ten files. The left side of the left bell chamber, the sides that face each other, the backs and the right spire have no mark that the points confirm. What lies in every hollow and under every lip has no border, so it is no outline but a soft tone on the mesh |
| 11, the brown line of the spires (61), 2026-12-27 | It was one stroke, dark and even all around. Each of the eight sides was measured on both towers. The line is 0.5 to 0.8 times as bright as the cream, and each side ends it at its own height, so each has its own numbers |
| 11, dirt without a border, 2026-12-27 | It became small dark specks, spread like noise. The scan shows a thin film in soft patches with clean stretches between, so dirt now only gets thinner and thicker, and each paint has a colour for a thin film. The dark lines that the scan shows below the lips of the gabled cornices (56) and of the narrow mouldings (55) were missing and are built |
| 11, the underside of the narrow mouldings over the bell chambers (55), 2026-12-27 | Over the blue corner stones it is blue, on all four sides of both towers. The points show it, and it was built white |
| 11, the rooms of the bell chambers (53, 54), 2026-12-27 | They were built of the cream of the spires and looked half as bright as their openings. In the points they are 0.8 to 1.1 times as bright. Now they are old white plaster with dirt, more in the left tower. The sills have dirt as the points show it |
| 11, the vanes (222) once more, 2026-12-27 | One sheet without openings and without the thin strip. Only about twenty points spoke for those |
| 11, the gap in the gable moulding (32), 2026-12-27 | It was a zigzag with a light brown core behind it and looked like a flat box. In the scan it is one dark line, nearly straight and about 2 cm high, wider only at its left end. It is built so |
| 11, places where two faces lie in one plane (issue 60), 2026-12-27 | Drawn from two sides each at 4300 K. The back of the gable, the dark body behind the leaves and the keystone do not show. Between the landing and the platform there was a straight border of tone, because each had its own clouds. The scan has none, so the clouds run on |
| 11, the rounds, 2026-12-27 | Two of six. The second one changed nothing that one sees at full size, except the border on the landing |

## Risks / Trade-offs

- [The right tower quietly becomes a copy of the left] → measures in separate files, a test, side by side in every report, and the first deliberate fault.
- [The conductors are seen only as shadows] → *partly seen*, two directions of sight for each stretch, and said in the document. If a stretch cannot be settled it is built in the simplest way a builder would choose, and named.
- [Backs and nave sides fail the check of thin surfaces because of the points from the air] → a reason for each, after a look at a section. The wall stays a plane.
- [The insides are half invented] → simple, *partly seen* or *invented*, and judged in the *belfry* picture.
- [The new limit finds something on the front] → only entry 13, as measured. Anything else is a finding for the parent, not a reason to loosen it.
- [Both towers in one group are much for one session] → groups are cut by height, and a group may stop after a finished task with everything committed.
- [CI proves none of this] → the pull request says so.
