# Design

## Context

See proposal.md for the reasons. The change follows the arc's [map](../../../../docs/architecture/church-rebuild.md), [design-look.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md) and [design-blueprint-and-checks.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-blueprint-and-checks.md). It fills the region **surroundings**. The map fits.

Everything below was measured while planning, on 2026-12-28, with throwaway scripts and trials in Blender. They are in `out/church/plan-surroundings/` of the worktree, a start for `modeller` and not a substitute for its own work. `rebuild-nave` was still being built, so what depends on its last numbers is measured again after the merge (task 3.2).

**The ground**

| What | Found |
| --- | --- |
| Paving | **small set stones, 5.7 to 6.5 cm from one to the next**, uneven, in curved rows, grey-brown. The flower shapes (167) are outlines of four petals, 2.2 m wide, in light stones; borders (168, 169) are bands of the same stones, 22 to 35 cm wide. The list calls it "worn asphalt", which is wrong. Only the street is asphalt; paths, ramp and stairs are concrete |
| Slope | from -0.4 m at the forecourt to 3.4 m behind the church |
| A table of heights every 0.5 m, tested on points that it did not use (median) | forecourt 2.1 and 4.1 mm, beside the church 3.1 and 2.6, behind it 1.7, raised paths 2.6 and 4.5, left lawn 7.3. **Right lawn 17.9, bank 32, path above it 25.5** |
| The same with `rebuild heights`, which group 1 built | in the boxes of the row above: beside the church on the right 4.0 mm, left raised path 3.6. Over whole entries: forecourt 1.9, beside the church 3.6 left and 2.8 right, behind it 3.0, left lawn 7.2, right lawn 10.9, bank 14.9, path above it 23.8 |

Every 0.25 m follows noise; every metre leaves the paths at 4.4 to 8.6 mm.

## Goals / Non-Goals

**Goals:**

- The ground as captured, closed against the church, with a clean edge where the scan ends.
- Nothing stands on it that the scan shows only in part.
- All nine film pictures look finished, and the church stands out in them.

**Non-Goals:**

- Anything beyond the scan: land, street, trees, a horizon with things on it.
- Trees and shrubs.
- Grass that moves, seasons, and other light.
- A change of cameras, sun or exposure. That belongs to step 7.

## Decisions

### 1. The surroundings end where the scan ends, without trees (user, 2026-12-28)

> dont extend the land. keep the clean edge to where the scan ended. if something is only partially in the scan (trees) exclude it.

> lets drop all the trees

The second was said after seeing `t5-main-afternoon.png` and `t5-air-overcast.png`.

*Turned down by the user:* land, street and groups of trees that go on to the horizon, drawn from all nine cameras (`t3-*`, `t4-*`); and the two trees that the scan has in full, grown by script (`t5-*`).

*Decided by the parent on 2026-12-28:* the shrubs go with the trees. The one group that the scan has in full stood at the foot of the right middle tree, and growing plants by script for it alone is not worth it. The street stays out as well (decision 2).

Nothing else stops for the user. `modeller` decides by the scan and the agreed design, and the last group writes the decisions into a dated document.

### 2. The edge

**Where the scan of the ground ends:** on the left along a line from x -18.0 at the front to -15.6 at the back. On the right at x 19.6 before the church, 18.0 at y 0 to 10, 19.2 beside the nave, 18.8 beside the rear wing. In front at y -9.2; only between x -9 and 7 it goes on to y -12.6, over the street. At the back from y 57.0 on the left to 56.2 on the right, and behind right nobody scanned the corner.

**The edge** has five straight sides with corners at (-17.7, -8.9), (18.35, -8.9), **(18.45, 46.4), (14.1, 56.1)** and (-15.35, 56.1). It lies 0.3 m inside the scanned ground in most places and 1.2 m at the right of the forecourt. Only beside the right tower it runs up to half a metre outside, because straight lines looked better than following that notch. Some 127 m² of scanned ground stay outside, 47 of them street.

The trial and its pictures (`t5-border.png`) still had the third and fourth corner at (18.5, 50.5) and (14.9, 56.1). `rebuild heights` found them 1.1 and 0.7 m outside the scanned ground. Moved, every corner lies on it, the command ends with 0, and only about 1 m² of scanned ground is lost. The slanted side behind right gets longer, 10.6 instead of 6.7 m.

| Inside the edge, without the raised paths and the ramp | Ground | Squares of 20 cm with fewer than 20 points | with none |
| --- | --- | --- | --- |
| before the church | 180 m² | 0.0 % | 0.0 % |
| left of it | 279 m² | 2.2 % | 0.2 % |
| right of it | 373 m² | 4.7 % | 0.8 % |
| behind it | 238 m² | 28.5 % | 3.3 % |
| all | **1,070 m²** | **8.5 %** | **1.1 %** |

Measured with `rebuild heights --edge -17.7 -8.9 18.35 -8.9 18.45 46.4 14.1 56.1 -15.35 56.1 --without 172 174 175 176`. With the paths it is 1,131 m², 8.3 % and 1.2 %.

These places, and those below car, people, trunks and shrubs, are filled smoothly from what lies beside them, and the notes of the parts list name the filled places. The paving and each lawn stay one part and are called *seen* as a whole. The largest are the strip beside the right tower and the ground below the leaves behind right.

**Spikes and mounds are gone in the trial.** They came from points of standing things. Now left-out things are taken out first, a square of the table that lies more than 10 cm off its neighbours counts as empty, and the heights along the edge are smoothed over about 4 m, which moves them by 1.2 cm in the median and 13 cm at most, at the bank. The ground follows that within 1.5 m.

**The side** goes straight down, 40 cm everywhere, in a plain warm grey without texture. So its lower edge rises with the ground. The ground and the raised paths are open below, where no camera looks: a closed underside would lie within 40 cm of scanned points and be held against them. The side is a new entry, *invented*.

- *Instead:* a side down to one flat bottom. Lost: it was 1 to 5 m high at the back and cut across four pictures (`t2-base-*`).
- *Instead:* an edge that goes out over the street. It takes in 47 m² more of scanned ground, but as a tongue 14 m wide between unscanned corners. In `t5-street-main-afternoon.png` the front edge looks broken. Lost: the user asked for a clean edge. **Decided by the parent on 2026-12-28: the street stays out.** Four more corners would bring it back.

### 3. What goes and what stays

A thing stays only if the scan has all of it. Surfaces end at the edge. What only leaves or a car hide is not cut off; it stays. A thing is then *partly seen*, and of the ground the notes name what was filled in.

| Entry | In the scan | |
| --- | --- | --- |
| 189 seven trees | five are cut off by the end of the scan, the back left and the right middle one are in full | go (user) |
| 190 two groups of shrubs | the left one is cut off, the right one in full | go (parent) |
| 170 kerb at the street | cut off: runs out of the scan at both ends | goes |
| 171 street | a surface, beyond the clean edge | goes (parent) |
| 179 three kerbs of lawns | cut off: each reaches the end of the scan, the left one with both ends | go |
| Not on the list: a thin stem at (18.9, 29.7), a bush at (19.6, -5.0), the wall that goes on to the left of the left stairs at y 55.1 | cut off | new entries, left out |
| 162, 165, 166, 181, 187 paving, lawns, path above the bank | surfaces | stay, end at the edge |
| 163, 164, 167 to 169, 172 to 178, 182 to 184, 188 | in full. All seven flower shapes lie inside; petals that are missing are worn | stay |
| 180 round kerb | in full, see below | stays |
| 185, 186 right stairs, handrails | in full, hidden by leaves | stay, partly seen |

What goes becomes *leave out* with a note that says who decided it and why, and keeps its number. An entry of which only a part goes keeps its number for the rest, and what goes gets a new one.

**A left-out entry takes the points in its boxes out of the check and out of the table of heights.** The boxes of 179 hold the whole right lawn, those of 189 the ramp and the side of the right tower. So each of these entries gets new places that hold nothing that is built: trees and shrubs those of the scanned ones (207), kerbs a row of narrow boxes along their line. The box of 207 around the right shrubs (x 14 to 18.7, y 25.7 to 29.6) reaches below the ground today and empties some 10 m² of it, so its lower side is raised above the ground.

**The round kerb (180)** stood around the front right tree. The scan shows a ring of about 1 m, 10 to 12 cm above the paving: its front half well, two short arcs of its back. Between ring and trunk it has next to no points, so nobody knows what fills it. It gets earth a little below its top, *invented*. A strip behind it, which the trunk hid from the scanner, is filled in from beside.

**The lawns lose their kerbs.** They meet the paving with an uneven edge of earth instead. That follows from the rule; it is the one place where the rule takes away something that one would look for.

### 4. The floor of the film pictures

Only the film pictures get it. It is no part of the church file, of the check or of the comparison pictures.

Below the horizon the sky is dark, so its lower half is drawn in the colour of the horizon. Tried from *main*, *air*, *right-side* and *straight-on* in both lights (`t5-floors-afternoon.png`, `t5-floors-overcast.png`). The number is the brightness of the right bell chamber, which was 40 on the approved ground:

| | To the eye | Chamber |
| --- | --- | --- |
| No floor | clean, but the church floats and has no shadow | 104 |
| Dark or middle grey | a black plain in the afternoon, heavier than the church | 56, 58 |
| Light grey | calm, the church stands out | 63 |
| Light grey, and only the camera sees the changed sky | the same | 46 |
| **The same, and the floor throws back only as much light as paving** | **the same** | **40** |

**The last one is chosen:** `t5-*`, all nine cameras in both lights, still with two trees and shrubs. The floor (205, 203, 200) starts at the lower edge of the side and runs outwards from there. Between 30 and 110 m from the church it fades into the horizon, so there is no line. It throws light back like (124, 117, 113). Values of 255 in *main*, afternoon:

| Place | Approved ground | With floor and paving |
| --- | --- | --- |
| right chamber, front opening | 40, 37, 36 | 40, 37, 36 |
| left chamber, side opening | 117, 113, 111 | 117, 113, 111 |
| under the cornice | 154, 147, 144 | 148, 140, 136 |
| blue foot of the front | 133, 132, 149 | 133, 131, 148 |

The cornice gets slightly darker because of the real paving. So the ground is not what makes the bell chambers dark, and nothing is changed for them. `film` hands the lower edge of the side to Blender, and colours and distances are recorded in `building.toml`. A building without such an edge has no floor and gets the pictures of today.

**No camera looks wrong with the edge.** Two are weaker than the others: in *back-right* and *back-left* the floor takes the lower quarter of the picture, and the edge rises and falls across it. Cameras that stand some metres closer would help; that is for step 7. In *back-right* the trial's floor shows soft folds, because it keeps every height of the edge far out. It has to level out within 10 m. (Built in group 3: within 10 m the folds are gone, and from there each direction runs on level, at a height that leans as the whole ground does. One level all around looked like a dune behind the church, where the edge is 3.8 m higher than in front. At the far right of *main* a soft line of 18 of 255 is left, against 25 in the trial.) In *left-side* and *air* the long shadow of the church lies on the floor, blue as the sky.

### 5. The ground is a table of heights

A sheet through measured heights every **half metre**, smooth between them. The table is measured by a command, `rebuild heights`, and lies as a text file in git, in millimetres. A region opens no file, so the build hands it over like outlines. Places without points stay empty in it, and the region fills them (decision 2).

- *Instead:* a throwaway script, as for the roofs. Lost: 10,000 numbers that nobody can make again or check.
- *Instead:* a few planes. Lost: 13 to 16 mm even every 2 m.

**No scanned triangle:** the sheet has its own even squares of 25 cm, finer at borders. Stones, joints and crumbs come from the material. Stairs, paths, ramp, the kerb of the bank and round mouths are bodies of their own, each measured. The sheet runs 10 to 20 cm under the church and ends there.

| Surface | How |
| --- | --- |
| Stones | a new material of the kit with a pattern of cells, whose rows follow lines that the region stores on the mesh. At the nearest film camera, *door*, a stone is 10 pixels wide, so relief from the material is enough |
| Flower shapes, borders | outlines traced from above in `outlines/ground.toml`, each flower on its own. The rows follow them |
| Patches, earth, missing stones, dark joints | outlines and soft tones as on the walls, from the first mark |
| Lawns, bank | green, dry grass and red earth where the scan has them, with blades (decision 6) |

- *Instead:* each stone a body. Lost: 280,000 bodies for a relief of 2 mm.
- *Instead:* the approved asphalt, because the list says so. Lost: the scan is the source, and the user wants the condition as captured.

The paving was never approved. It gets a sample beside the scan and a card in `Changes`.

**Right lawn, bank and the path above it** cannot come within 1 cm, because points lie on blades and between them. Each gets a written reason that **says how far it reaches**: 2.5 cm for the right lawn, for the others the measured value plus a fifth, at most 4 cm. Only the right stairs (185) have 5 cm: leaves hide them, so the scan has 3,300 scattered points there, and no shift of the steps gets closer than 3.9 cm. A lawn 10 cm too high then still fails. A looser limit or a reason without an end would excuse any height, and *partly seen* would be untrue.

### 6. Grass is written out, not copied

Tufts stand within 18 m of a film camera that sees them, get fewer up to 30 m, and end there. The trial has 23,000 with 16 blades each. Earlier the plan had a new kind of part for this, which is kept once and placed many times. Without leaves it is not worth it:

| | Triangles | In the record (calculated) |
| --- | --- | --- |
| With copies, as in the trial, five triangles for each blade | 480 stored, 1.8 million seen | 1 MB, and new code in build, record, comparison and check |
| Written out, as in the trial | 1.8 million | 96 MB, beside 63 MB of the whole church. Lost |
| **Written out, one triangle for each blade** | **370,000** | **19 MB. No new code** |

A blade is 4 mm wide, which is less than one pixel from the nearest film camera, 6 m away, so its bend hardly shows. If it does, blades nearer than 10 m get two triangles; the limit has room for that.

**Blades are no ground.** Points near a blade would count as near the ground and hide a wrong lawn. `rebuild-nave` built what is needed: a part can state its mean surface, which the check measures instead, and the build stops where the part lies more than 6 cm from it. So the blades of each lawn are one part, *invented*, whose mean surface is the soil, and none is higher than 6 cm. The few weeds at the walls (164) are *seen* and are measured as they are.

### 7. Seams

| Seam | Measured | To do |
| --- | --- | --- |
| Left rear door, y 27.0 | z 1.38 at x -12, 1.49 at -11.3, 1.555 at -10.85. Leaves end at 1.585 | the raised path (172) rises to the leaves. It lies 10 cm too low today and leaves a black gap |
| Right rear door, y 27.0 | 1.384 at x 10.7, 1.36 at 11.0, 1.27 at 11.5, 1.15 at 12.1. Leaves end at 1.385 | the same with 175, which has to begin at the leaves |
| Left front door | 1.21 to 1.27 before the step, whose top is at 1.33 to 1.41 | meets the step's foot at 1.15 |
| Right front door | 1.225 to 1.232 at x 10.7, 1.204 at 11.8 | meets it |
| Long walls | along x ∓11.05, left and right: y 5 1.157 and 0.973, y 14 1.321 and 1.183, y 23 1.392 and 1.228, y 32 1.599 and 1.374 | the sheet runs under them |
| Rear wing before the raised strip | y 33 1.608 and 1.373, y 39 1.802 and 1.609, y 48 2.127 and 1.954. Back wall 2.154 at x -10 to 2.013 at 10 | the same |
| Platform, steps | border 168 along y -1.4 | the lowest step stands in the paving, not on it |

The rough surroundings in `volumes.py` are corrected with them. No other region is touched. A test of the real church walks along its foot in steps of 10 cm and compares leaf and ground at the four side doors. Reason 136 waits for the ground; it and every other one that names it are measured again in the full check of group 6 and removed if nothing needs them.

### 8. Budgets

Limits of the surroundings alone. Those of the church stay.

| What | Limit | From |
| --- | --- | --- |
| Triangles | **800,000**, grass included | trial: ground 73,000. As much again at borders, 150,000 for stairs, paths and railings, 370,000 for grass, reserve. The 450,000 of the last version did not count what was copied, 2.7 million |
| Build | **20 s of their own**, beside the 90 s of the church, which takes 109 s today (#67) | trial 1.6 s, with copied grass and without marks on the ground |
| `church.blend` | 130 MB | trial 108, the church alone 107. Written-out grass adds at most some 19 |
| Full check without pictures | 15 min and 10 GB, as before | 891 s and 4.3 GB with the nave (#67), so the ground may push it over. It is measured in the one full check of 6.2. If it is over, the report says so and it is added to #67. The limit stays, and nobody spends hours on it here |
| One film picture | 30 s with a graphics card, 5 min without, as before | trial 17 s with one. The time without one is not measured again |

### 9. Tests

The user cut the testing on 2026-12-28: "i think we're being overzealous with the testing". So there is one full check of the whole church, at the end of group 6, and one `build --twice` before it. Groups 4 and 5 check their own region once each, at their end.

Heights, the edge and reasons are tested without Blender, so CI runs them. Floor, paving, grass and seams need Blender. `test_the_empty_regions_of_the_church` goes, because no region is empty any more and `test_empty_regions_show_their_rough_shapes` proves the same with the small house.

**No fault is built into the real church on purpose.** Small tests show that the new checks find one: a corner of the edge 1 m outside the scan (done in group 1), a reason that does not reach to a lawn 10 cm too high, and grass that does not hide a lawn 10 cm too low. The rough ground before the rear doors is 10 cm too low today, so the test of the seams has to fail on it first.

*Given up with this:* a demonstration on the real church that a flower shape left out, or grass that differs from run to run, is found. The parts list and `build --twice` still look for both.

A limit changes only if a right surface fails, by the rule of the towers (design 10 there), and then with a test first.

### 10. What makes a picture look unreal

Each group of `modeller` goes through design 13 in `openspec/changes/archive/2026-12-27-rebuild-front/design.md`. This region adds:

| Fault | How to find it |
| --- | --- |
| The edge has a spike, a mound or a step | *main*, *right-side*, and *back-right* along its whole length |
| The floor has folds, a line at the horizon, or no contact with the side | *back-right*, *straight-on*, *air* |
| Grass and earth like a camouflage; grass that ends in a line or stands like bristles | *air* overcast, *right-side* |
| The paving is a net, or its rows run through a flower | *door*, and from above at 300 pixels for each metre |
| Things float: tufts, stairs, railings | contact shadows in *right-side* and *door* |

### 11. Order and owners

| Group | Owner | Waits for `rebuild-nave` | Time |
| --- | --- | --- | --- |
| 1 Heights (done) | `apply` | **no** | 1 h |
| 2 Paving and its outlines (done) | `modeller` | **no** | 2.5 h |
| 3 Merge, tools, the decisions | `apply` | yes | 1.5 h |
| 4 List, ground, edge, seams | `modeller` | yes | 2.5 h |
| 5 Surfaces, railings, grass | `modeller` | yes | 2.25 h |
| 6 Rounds, at most two, and the full check | `modeller` | yes | 1.25 h |
| 7 Limits, documents | `apply` | yes | 1 h |

12 h instead of 15, because of the shorter testing. Groups 1 and 2 are done, and 8.5 h are left, all after the merge. The times were estimated from the commits of `rebuild-nave`, and what was cut is an estimate as well. They hold for agents, one after the other, on a shared computer.

Groups 1 and 2 only add files, or touch files that `rebuild-nave` left alone, but for a few lines in `__main__.py`, `kit/samples.py` and the vocabulary, which the merge joins.

## Risks / Trade-offs

- [The place looks bare without trees, street and kerbs] → that is what was decided. The page shows a card for each entry that went, with its reason.
- [One triangle for a blade looks like a splinter] → looked at in group 5 from the nearest cameras, with room for two.
- [The paving differs from the approved asphalt] → a sample beside the scan, and a card on the page.
- [8.5 % of the ground has few or no points] → filled from beside, and listed.
- [The floor is taken for a part of the model] → it is not in the file, and the README says so.
- [`rebuild-nave` ends with other numbers than its plan] → doors and wall feet are measured again in group 4.
- [CI proves nearly none of this] → the pull request says so.
