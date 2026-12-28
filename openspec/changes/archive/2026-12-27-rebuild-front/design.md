# Design

## Context

Region of [the map](../../../../docs/architecture/church-rebuild.md): the front, with what it asks for in the volumes, the kit and the shared tools. The look is settled in [design-look.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md), the checks in [design-blueprint-and-checks.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-blueprint-and-checks.md).

Looked at and measured while planning, on 2026-12-26. The pictures are in `out/church/plan/` of the worktree.

| What | Result |
| --- | --- |
| The front wall | It is not flat. Over 2.2 million points a flat wall at `FRONT` has a median of 1.8 cm and 54 % within 2 cm. The best leaning plane has 1.0 cm and 82 %, so it would fail too. At the left end the wall lies at y 0.055 below and 0.004 above, at the right end at 0.022 and -0.016, and in the middle it bulges to -0.04 between z 5 and 8 |
| Its weight | The place of entry 1 has 3.0 of the region's 6.3 million points |
| The gable | It has two faces. Inside the arch moulding it lies at y 0.315, which is `GABLE_FACE`. Outside of it, below the scrolls, it lies at 0.44 to 0.50. The top of the moulding is a ledge that goes back to about y 0.6 |
| The large cornice | Its lip is at y -0.46, and the rough shape puts it at -0.54 |
| The steps | The treads are at 0.13, 0.26, 0.41, 0.56, 0.72 and 0.86, up to 5 cm lower than the rough ones, and worn hollow. The corners are rounded |
| The platform | Its top falls from 0.93 at the left end to 0.75 at the right one, at y -0.85. At the left its upper edge is a thin slab that lies a little further back |
| Today's check | 7 min 7 s for the whole church, 161 million points. The rough front has 1.9 cm and 52 % |
| A film picture | Rough church, 1920 by 1080, with start of Blender: 6 s with the GPU, 22 s without |
| Triangles in the kit's samples | front window with balcony 19,680; its railing alone 14,848; red wall 294,890 with 180 spots and all its marks; all samples 501,168. All are built, and one is drawn, in 30 s |
| Kit | `CEMENT` reads no marks. The streaks of a stain on plaster always run down |
| Photo and not condition | People on the band, the platform and the left half of the steps, their shadows, the shadows of cornice, balconies and hands of the clock, and the borders between two photos |

**Warmth of the sun**, tried on the rough church in the kit's plasters. Only the colour of the sun changed, except in the last row. Values are red, green, blue of 255, on the front of a tower, the front wall and the right nave wall:

| Sun | Blue plaster | White plaster | Red plaster |
| --- | --- | --- | --- |
| overcast, for comparison | 135, 142, 172 | 211, 210, 204 | 159, 117, 99 |
| as today, about 3700 K | 114, 108, 126 | 184, 169, 158 | 196, 123, 85 |
| about 4300 K | 115, 115, 136 | 183, 174, 167 | 195, 130, 97 |
| about 5000 K | 116, 122, 146 | 183, 179, 174 | 194, 138, 109 |
| as today, with the camera's white balance at 5000 | 102, 112, 149 | 175, 172, 177 | 188, 127, 107 |

## Goals / Non-Goals

**Goals:**

- Every one of the front's 36 entries to build is made from measured numbers, and the front passes all four checks.
- The main shot, the straight-on picture and the picture of the door would be taken for photos at first sight, or the report says exactly what prevents it.
- The volumes hold what the towers need to continue the front, so that `rebuild-towers` can start from them.

**Non-Goals:**

- The towers, the ground and the nave. They stay rough and grey beside the finished front, and are not judged.
- The choice of the light. The recorded warmth stays as it is until the user has chosen.
- Views from the scan's own points (#50). See decision 11.
- Moving film. All pictures are stills.

## Decisions

### 1. No stop for the user

The user said on 2026-12-26 that they do too much micromanagement, and agreed to be asked three things in the rest of the arc: the finished front with the towers and the warmth of light, the finished church, and a real surprise that changes the plan or cannot be undone. So nobody asks them anything in this change. Whoever is in doubt decides by the scan and the agreed design, writes the decision and the reason into the report, and goes on. The parent session looks at the pictures after every group of `modeller` and hands weak work back with words for what is wrong.

Decided in place of the user while planning:

| Question | Decision | Reason |
| --- | --- | --- |
| A mark that may be a shadow or dirt on a photo | It is not copied as something that it may not be. `modeller` decides, records it as *partly seen* or *invented*, or leaves it out, and lists it | A wrong mark stands out, a missing one does not |
| A mark that the list does not name | No new entry. See decision 5 | The list would grow by many small spots, and the user would have to approve them |
| A thing, not a mark, that the list does not name | It gets the next free number at the end, with its place and a note, and is built. The day of the review stays | The list has to name everything. The user sees the new cards together with the front |
| The film cameras | *main*, *straight-on* and *door* are framed anew, without moving where they stand | The right spire is cut off in *main*, and the lower steps in *door*. The design of the look leaves the framing open |
| Which candidates of warmth | 3700, 4300 and 5000 kelvin | See decision 8 |

**The map's structure stays, so `amendments` stays 0.** The sittings are a way of working. Kinds of thing, regions and who owns what do not change. A script in several files is still one region's script, and the map says that a region asks the kit and the volumes for what is missing. No region has read them yet, so a correction invalidates nothing.

### 2. Where the front meets its neighbours

All shared numbers are in `volumes.py`. Group 2 checks each in a section, corrects it and adds what is missing. The numbers in brackets are what planning measured.

| Seam | In the volumes |
| --- | --- |
| Front wall and shafts | `FRONT` becomes the wall's place at both ends, below and above (0.055 and 0.004 left, 0.022 and -0.016 right). `FRONT_EDGE` stays 7.2 |
| Narrow moulding, blue fields and large cornice, which run on over the towers | their profile, and their height at both ends. The front falls by about 5 to 10 cm to the right |
| Blue band and the plinths | the height of its upper edge at both ends (2.23 and 2.10) |
| Gable and bell chambers | both faces of the gable, inside and outside the arch, and the height of its moulding at both ends |
| Gable and the roof behind it | the back of the gable, before which the roof begins |
| Platform | the height of its top along x and y, because both towers stand on it |

- **Bodies overlap at a seam.** The wall, the band and the gable reach 10 cm into the towers, as the rough wall does. Two faces never lie in the same place.
- **What only the front needs** is in the front: the uneven face of the wall, the scrolls, the clock, the door.
- The rough shapes of the front follow the corrected numbers, because the tests compare them.

### 3. Files and hierarchy

`regions/front.py` holds `build(site)` and calls one file after the other in `rebuild/church/front/`: `wall.py`, `gable.py`, `moulding.py`, `clock.py`, `cross.py`, `door.py`, `windows.py`, `steps.py`, `railings.py`. They share `faces.py`, `traced.py` and `lines.py`. One file for 36 entries would be longer than any in the project. The build loads the region's file by its path, so a folder beside `regions/` with an own name cannot be mistaken for it. The two tests that read imports learn about it.

Lost: a package `regions/front/` beside `regions/front.py`, because two things would have one name; the parts of the front in the kit, because no other region needs them.

### 4. How the hard shapes are made

| Entries | How | Kit or region |
| --- | --- | --- |
| 1 Wall | A closed slab whose face is a grid of measured offsets, about every 40 cm in the numbers and at most 20 cm in the mesh, as in the sample *white-plaster*, but over the whole wall. Holes for door and windows. Scored lines with `plaster.score`, measured one by one, with how clear each is | region |
| 2, 26 Band and fields | Thin bodies in front of the wall that follow its face. The band has a hollow curve up at the towers | region |
| 25, 27, 29 Mouldings | Profiles from sections at three places or more, swept from left to right with the measured fall. The top of the cornice is a body of its own, of cement | profile in the volumes, body in the region |
| 30, 33 Gable and cover | The outline of the scrolls from a view of 400 pixels for each metre, left and right on their own, because they are not mirror images. The cover is a rounded bead that is swept along that outline, with slabs on top. Where a hollow is too tight for the profile, the path is split at the tip and both runs meet in a mitre | region |
| 31, 32 Arch moulding | One profile along a path: level, up the corner, over the arch, down, level. `swept` takes an upright path already. Its deep top is a ledge that carries dust. The damaged part from x 5.95 on is a piece of its own, whose lower lip is gone and whose end is broken off at the tower | region |
| 34 to 36 Clock | A swept ring, a white plate, a sunk dial. Numerals are flat strokes at the measured angles, half a millimetre in front of it, and the hands are two bodies with a gap behind them, so that they throw a shadow of their own | region |
| 38 Cross | Bars and buds of blue metal | region |
| 10 to 12 Sandstone | Its arch is flat, not round, so the kit's frame does not fit. A profile along the measured path, with the moulded band, keystone and sill | region |
| 13 to 16 Door | Two leaves with `leaf` of the kit and the lines of its sample *main-door-leaf*, the right one as the mirror of the left. Board and fan with `relief`. A dark body stands behind the gap between the leaves | builder in the kit, the rest in the region |
| 17 Year | Strokes measured in a view of 1500 pixels for each metre, on a white plate. No font: its shapes would not be the measured ones | region |
| 19 to 23 Windows and balconies | `window` and `balcony` of the kit, each of the three with its own measured sizes. They differ by up to 10 cm | builder in the kit |
| 4, 6 Platform and steps | Lofted from measured outlines. The corners of the steps are round, the edges worn, the treads slightly hollow and sloped | region |
| 8, 9 Railings | Tubes. See below | region |

**The crossing bars (9)** are real bars and no picture with holes, which would need an image. Both railings together have about 130 bars. With six sides each that is some 2,600 triangles, so their number is no problem. The level bars lie behind the upright ones and touch them, so that no two faces lie in the same place. Their thickness of about 4 mm is a guess, and the entry says so. In *main* and *straight-on* the openings are about one pixel wide. There they have to look like an even veil, without stripes, and in *door*, where they are three to four pixels wide, like bars. If stripes appear, `modeller` reports it with a cut-out, and does not make the bars thicker than the scan allows.

**New in the kit:** only what the towers and the nave need as well. That is marks on cement and the direction of a stain (decision 5). Everything else above has one place in the church.

### 5. Marks

| File in `outlines/` | Side | What |
| --- | --- | --- |
| `front-wall` | front | smears, dark spots and the stains below the ridge (3) |
| `front-gable` | front | peeled places on the arch moulding, spots on wall and ring |
| `front-cornice` | front | cracks (28), lime on the lip, dirt below it |
| `front-cornice-top` | top | dust and stains on the cornice (29) |
| `front-platform` | front | cracks (5, places 1 and 2), places where the skin came off, dark runs, growth at the foot |
| `front-platform-right` | right | crack (5, place 3) |
| `front-steps` | front | joints (7) in the risers, broken places, spots |
| `front-steps-top` | top | the same joints in the treads |
| `front-door` | front | stains at the foot of the sandstone |

- **A mark with an entry** (3, 5, 7, 28) is a thing of its own at its place. The joints of both files of the steps are one thing: the second part is hung below the first.
- **A mark without one** gets the entry of the wall it lies on and is hung below that wall, with its own mark. The build already takes a repeated number below a thing for the same thing, so nothing is counted twice. The report lists these marks.
- **The broken edge (32) is shape and no outline**, and so are the hollow treads. Dust on the cornice top (29) is an outline on a surface that is a part of its own.
- **Scored lines belong to the wall.** The scan shows level ones every 36 cm or so, on the gable as well.
- **Direction of a stain:** a new optional key `runs = "across"`, for stains only; without it a stain runs down. The two smears to the right of the door, at z 4.1 and 4.75, were dragged sideways. Lost: smears as spots of tint, which have no streaks; turning the streaks for a whole wall, because the water marks below the balconies run down.
- **Cement learns marks** as painted wood did: dirt and growth, places where the skin came off, repairs and cracks. `kit/stone.py` says what the two numbers mean there, and a sample shows it beside the scan at the left end of the platform.
- **A box that a mark does not reach:** the places of 5 and 28 were drawn around groups of cracks. If the traced cracks are smaller than the place, the tolerance decides, and otherwise the place on the list is corrected, with the measured numbers in the report.

### 6. The kit's plaster on 150 m²

`design-look.md` wants fewer and larger spots on large walls. The wall gets some 40 to 80 spots of `tint`, placed by hand where the scan shows a tone and not a shadow, and denser within 4 m of the door. The scan's white is burnt out in the sun, so most of what is faint there cannot be measured. The kit's own variation stays, and its scale is checked for repetition in *straight-on*.

### 7. Checking one region

`check --region front` reads only the cubes of points that touch the region's zones and writes `checks-front.json`. Median and share are those of the full check, because the points are the same and the distance still goes to the whole church. The counts on squares at a seam can differ slightly, since points of the neighbour are missing, and the command says so. Only the full check counts at the end.

It is there because rounds need it: the front has 6.3 of 161 million points, and the full check takes over 7 minutes.

### 8. Warmth as one number

- `pictures.py` gets one constant, the temperature of the afternoon sun, 3700 K, in place of the fixed colour. Blender turns kelvin into a colour (`temperature_color`), which is scaled so that its largest part is 1, as today. So the strength of the sun, the exposure of -0.7 and the high contrast stay.
- `film --kelvin 3700 4300 5000 --only main straight-on` draws `main-afternoon-4300K.png` and so on. Without the option everything is as before.
- When the user has chosen, `rebuild-towers` changes the one constant. No second light is left in the code. The option stays, because the last step of the arc judges light again.

**The candidates** are 3700, 4300 and 5000 K. At 3700 the blue has only 12 more blue than red, at 4300 it is 21, at 5000 it is 30, and in the overcast light 37. The red keeps its strength in all three: red minus blue is 111, 98 and 85, against 60 in the overcast light. 4300 is the recommendation, to be confirmed on the front. Until the choice, the rounds are judged at 4300 and in the overcast light, because at 3700 a fault of the light would hide faults of the model.

Lost: the camera's white balance, which makes the red wall pink and shifts the sky; three named lights, which nobody would remove; a warmth from 0 to 1, which says nothing to anyone.

### 9. Framing

| Picture | Looks at | Lens | Before |
| --- | --- | --- | --- |
| *main* | 1, 5, 12.8 | 25 mm | 1, 5, 11.2 with 28 mm |
| *straight-on* | 0, 0, 13 | 50 mm | 52 mm |
| *door* | -0.4, 0, 4.4 | 23 mm | -0.4, 0, 5 with 28 mm |

Calculated from the volumes: in *main* the rod of the right tower then ends 46 pixels below the upper edge (71 above it before), in *straight-on* the left one 36 (16 before). In *door* the lowest step is 32 pixels above the lower edge (154 below it before), and the frame of the right window 34 below the upper one. A test holds this. `film --scan` draws the scan from the same cameras as `main-scan.png` and so on, without any light of its own, because the side views of `view` show nothing of how a slanted picture should look. The table in `design-look.md` gets the new numbers.

### 10. The limits of the checks

`apply` looks at them when the front is finished. `modeller` never does, and nobody loosens one to let the front pass.

1. The full check gives the numbers for each limit: median and share of the region; the squares that are off for each thin surface; how far each thing is from its place.
2. Every failure is looked at in a section. It is a fault of the model, which goes back to `modeller`; a hole or an object in the scan, which gets a reason; or a correct surface that the limit calls wrong.
3. Four faults are built in on purpose, one after the other: the wall flat at `FRONT`, the top of the cornice 5 cm too high, one window 15 cm to the side, one hook left out. Each has to fail the check.
4. **A limit changes only if** a correct surface fails it, or one of the four faults passes it. It is not made looser than what still catches the four. Then the change is made in the code, in `rebuild-checks` and as a dated entry in `design-blueprint-and-checks.md`. Otherwise the entry says that they stay, with the numbers.

The front has another kind of surface than the tower of the trial: one large wall with half of the points. So the table also shows the share without entry 1, which says whether the wall hides the rest.

### 11. #50 stays open

The front can be judged without it. The small things of its list have between 27 and 773 points at each place (37, which turned out to be no thing, 22 and 24), and `section` shows those. If `modeller` cannot decide what a thing is without a view of the points, it says which, builds the simplest thing, and marks it *partly seen*.

### 12. Budget

| What | Limit | From |
| --- | --- | --- |
| Triangles of the front | 500,000 | Three windows with balconies need 60,000. The better trial tower had 960,532 |
| One build of the church | 60 s | All samples, also 501,168 triangles, are built and one drawn in 30 s |
| The full check without pictures | 15 min, at most 10 GB of memory | 7 min today; the machine has 15 GB |
| One film picture | 30 s with the GPU, 5 min without | 6 and 22 s on the rough church |

A marked wall can explode: in the kit, the slab of the red wall once had 3,139,162 triangles, because it was built from strips of 5 m by 10 cm, and 438,598 with faces of 10 by 10 cm. So the number for each part is looked at after each group. What is over the limit is made coarser where no camera is near. Nothing requires a GPU.

### 13. What makes it look like a photo

After each group, and in the last one in rounds, `modeller` looks at the pictures in full size, overcast and at 4300 K, beside the scan from the same camera. It looks for this, and names what it found for each point:

| Fault | Where it is likely |
| --- | --- |
| Flat or empty surface | the white wall between the windows and beside the door |
| Edges that are too sharp | steps, platform, cornice lip, sandstone, cover of the gable. No outer edge of plaster or stone is sharper than 3 mm |
| Repetition | the three windows and balconies, the scored lines, spots and noise on the wall |
| Things that float or cut into each other | railings on the platform, hooks, hands of the clock, balconies on the leaning wall |
| Light leaks, and views into the hollow behind the wall | between leaves, around windows, under the cornice, between gable and roof |
| Missing contact shadows | feet of the railings, sill, foot of the wall, clock |
| Seams to the rough neighbours | both shafts, both ends of the cornice and the gable, the ground at the lowest step |

A round is: look, name the worst three faults, fix, draw again, keep the pictures. It ends when nothing is left that a stranger would notice first, or when what is left cannot be solved within the front; then the report says what it is and what it would need. After six rounds `modeller` reports in any case, and the parent decides whether it goes on.

### 14. Order and owners

| Group | Owner |
| --- | --- |
| 1. Tools and documents | `apply` |
| 2. Volumes and large shapes | `modeller` |
| 3. Gable, clock and cross | `modeller` |
| 4. Door and windows | `modeller` |
| 5. Steps and railings | `modeller` |
| 6. Marks | `modeller` |
| 7. Rounds | `modeller` |
| 8. Limits, candidates of light, whole-change check | `apply` |

One agent works at a time. After each of groups 2 to 7 the parent looks at the pictures and hands the group back or gives out the next one. Group 2 builds all large bodies at once, because the first real part of a region removes all its rough shapes.

### 15. Tests

| What | How |
| --- | --- |
| Files of a region, the key `runs`, framing, the options of `film` and `check` | plain tests, in CI |
| Streaks of a stain, marks on cement, warmth, the scan from a film camera | `@pytest.mark.blender`, on this machine |
| The real church builds, each of the 36 entries has as many things as places, the budget of triangles | one test marked `blender`, which needs no scan |
| Distance to the scan | `check`, on this machine, because CI has no scan |
| Whether it looks right | nobody's test. `modeller` and the parent look, and in the end the user |

### 16. Corrected while building

2026-12-27. The plan counted 37 entries: 1 to 38 without 18. The numbers above are corrected to what is built, which is 36.

| Entry | The plan said | Now |
| --- | --- | --- |
| 14, white inner posts of the door | built with `relief` | Left out. They are the hinged ends of the open leaves: 6 cm wide and as thick as a leaf. Two leaves of 1.33 m fill the opening of 2.65 m, so there is no room for posts |
| 37, two small holes in the dial | built with the clock | Left out. They are gaps in the scan, where the round ends of the hands hid the dial from the laser |
| 215, foot of the curved gable | not on the list | New, by the rule in decision 1 for a thing that the list does not name |

The notes in `parts.toml` hold the reasons. The day of the review did not move, so the user has not seen these three yet. They see them as new or corrected cards together with the front.

## Risks / Trade-offs

- [The front looks good beside the scan and still not like a photo, because sky, ground and neighbours are bare] → The report separates what belongs to the front from what later steps bring.
- [Scrolls and tips of the gable are too tight for a swept profile] → `swept` refuses this by name. Decision 4 splits the path.
- [The measured face of the wall copies noise of the scan] → One number about every 40 cm, each a median of many points, and a look at the grey picture in grazing light.
- [Thin surfaces on the cornice, the ledge of the arch and the treads fail] → They face up and have few points. They are measured in sections before they are built, and group 2 checks them.
- [A run of `modeller` ends before its group does] → Each group ends with a commit and pictures, and each task in it can be committed alone.
- [The towers need another seam than the front was given] → They change the volumes, and the front is built again from them. This is why its script takes the numbers from there.
- [Blender tests and the check do not run in CI] → As before. They run in the local gates before the push, and the report quotes them.
