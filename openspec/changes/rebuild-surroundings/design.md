# Design

## Context

See proposal.md for the reasons. The change follows the arc's [map](../../../docs/arcs/open/agent-rebuild/map.md), [design-look.md](../../../docs/arcs/open/agent-rebuild/design-look.md) and [design-blueprint-and-checks.md](../../../docs/arcs/open/agent-rebuild/design-blueprint-and-checks.md). It fills the region **surroundings**. The map fits.

Everything below was measured while planning, on 2026-12-28, with throwaway scripts and trials in Blender. They are in `out/church/plan-surroundings/` of the worktree, a start for `modeller` and not a substitute for its own work. `rebuild-nave` was still being built, so what depends on its last numbers is measured again after the merge (task 4.2).

**The ground**

| What | Found |
| --- | --- |
| Paving | **small set stones, 5.7 to 6.5 cm from one to the next**, uneven, in curved rows, grey-brown. The flower shapes (167) are outlines of four petals, 2.2 m wide, in light stones; borders (168, 169) are bands of the same stones, 22 to 35 cm wide. The list calls it "worn asphalt", which is wrong. Only the street is asphalt; paths, ramp and stairs are concrete |
| Slope | from -0.4 m at the forecourt to 3.4 m behind the church |
| A table of heights every 0.5 m, tested on points that it did not use (median) | forecourt 2.1 and 4.1 mm, beside the church 3.1 and 2.6, behind it 1.7, raised paths 2.6 and 4.5, left lawn 7.3. **Right lawn 17.9, bank 32, path above it 25.5** |

Every 0.25 m follows noise; every metre leaves the paths at 4.4 to 8.6 mm.

## Goals / Non-Goals

**Goals:**

- The ground as captured, closed against the church, with a clean edge where the scan ends.
- Nothing stands on it that the scan shows only in part.
- All nine film pictures look finished, and the church stands out in them.

**Non-Goals:**

- Anything beyond the scan: land, street, trees, a horizon with things on it.
- Leaves and grass that move, seasons, and other light.
- A change of cameras, sun or exposure. That belongs to step 7.

## Decisions

### 1. The surroundings end where the scan ends (user, 2026-12-28)

> dont extend the land. keep the clean edge to where the scan ended. if something is only partially in the scan (trees) exclude it.

*Turned down by the user:* land, street and groups of trees that go on to the horizon. It had been built and drawn from all nine cameras (`t3-*`, `t4-*`) and was the first version of this plan.

Nothing else stops for the user. `modeller` decides by the scan and the agreed design, and the last group writes the decisions into a dated document.

### 2. The edge

**Where the scan of the ground ends:** on the left along a line from x -18.0 at the front to -15.6 at the back. On the right at x 19.6 before the church, 18.0 at y 0 to 10, 19.2 beside the nave, 18.8 beside the rear wing. In front at y -9.2; only between x -9 and 7 it goes on to y -12.6, over the street. At the back from y 57.0 on the left to 56.2 on the right, and behind right nobody scanned the corner.

**The edge** has five straight sides with corners at (-17.7, -8.9), (18.35, -8.9), (18.5, 50.5), (14.9, 56.1) and (-15.35, 56.1), as in `t5-border.png`. It lies 0.3 m inside the scanned ground in most places and 1.2 m at the right of the forecourt. Only beside the right tower it runs up to half a metre outside, because straight lines looked better than following that notch. 126 m² of scanned ground stay outside, 47 of them street.

| Inside it, beside the church | Ground | Squares of 20 cm with fewer than 20 points | with none |
| --- | --- | --- | --- |
| front | 250 m² | 0 % | 0 % |
| left | 251 m² | 2 % | 0 % |
| right | 344 m² | 6 % | 1 % |
| behind | 248 m² | 32 % | 5 % |
| all | **1,094 m²** | **9.8 %** | **1.5 %** |

These places, and those below car and people, are filled smoothly from what lies beside them and are called *partly seen* where a thing stood on them. The largest are the strip beside the right tower and the ground below the leaves behind right.

**Spikes and mounds are gone in the trial.** They came from points of standing things. Now left-out things are taken out first, a square of the table that lies more than 10 cm off its neighbours counts as empty, and the heights along the edge are smoothed over about 4 m, which moves them by 1.2 cm in the median and 13 cm at most, at the bank. The ground follows that within 1.5 m.

**The side** goes straight down, 40 cm everywhere, in a plain warm grey without texture. So its lower edge rises with the ground. The body is closed below. The side is a new entry, *invented*.

- *Instead:* a side down to one flat bottom. Lost: it was 1 to 5 m high at the back and cut across four pictures (`t2-base-*`).
- *Instead:* an edge that goes out over the street. It takes in 47 m² more of scanned ground, but as a tongue 14 m wide between unscanned corners. In `t5-street-main-afternoon.png` the front edge looks broken. Lost: the user asked for a clean edge. If they want the street, four more corners bring it back.

### 3. What the edge cuts off is left out

A thing stays only if the scan has all of it. Surfaces end at the edge. What only leaves or a car hide is not cut off; it stays, *partly seen*. A crown counts as cut when its outer side is a straight line where the scan ends, instead of getting thinner.

| Entry | Place | In the scan | Evidence | |
| --- | --- | --- | --- | --- |
| 189 left front tree | x -17.6 to -14 | cut off | no trunk. 80 % of its outer side, 12.5 m long, lies within 15 cm of one line | goes |
| 189 left middle tree | x -17.6 to -13 | cut off | no trunk. 62 % of 16 m on one line | goes |
| 189 **back left tree** | trunk (-8.7, 51.4) | **in full** | crown x -14 to -4.7, y 48 to 56. It thins out before the scan ends, 1.5 m on the left and 0.9 m at the back; at most 28 % of any side on a line | **stays** |
| 189 right front tree | trunk (16.8, 2.9) | cut off | crown 5.4 m wide to the left of its trunk and 1.6 to the right, where it ends in a straight upright face at x 18.4: 3,045 filled cubes of 10 cm in one half metre, 713 in the next, then 17 | goes |
| 189 right thin tree | stem (17.3, 22.0) | cut off | 88 % of 8.5 m on one line at x 18.55 | goes |
| 189 **right middle tree** | trunk (15.2, 29.4), two stems | **in full** | crown x 12 to 18.5, 0.7 m inside the end of the scan, and thinning out. The step at x 16.35 is the end of one of two scans; the other shows the rest | **stays** |
| 189 back right tree | trunk (16.0, 47.9) | cut off | crown up to x 19.8, where the scan ends, and a straight back at y 55.8 | goes |
| 190 left shrubs | x -16.4 to -14 | cut off | 75 % of 4 m on one line | goes |
| 190 **right shrubs** | x 14 to 18.5 | **in full** | thin out 0.6 m inside the end of the scan | **stay** |
| 170 kerb at the street | y -11.8 to -9.2 | cut off | runs out of the scan at both ends | goes |
| 171 street | y -12.6 to -9.9 | a surface | lies beyond the clean edge (decision 2) | goes |
| 179 three kerbs of lawns | both sides | cut off | each reaches the end of the scan, the left one with both ends | go |
| 162, 165, 166, 181, 187 paving, lawns, path above the bank | | surfaces | | stay, end at the edge |
| 163, 164, 167 to 169, 172 to 178, 180, 182 to 184, 188 | | in full | all seven flower shapes lie inside; petals that are missing are worn. The round kerb of the right front tree (180) stays, filled with earth | stay |
| 185, 186 right stairs, handrails | x 9.9 to 13 | in full | leaves hide them | stay, partly seen |
| Not on the list: a thin stem at (18.9, 29.7), a bush at (19.6, -5.0), the wall that goes on to the left of the left stairs at y 55.1 | | cut off | | new entries, left out |

What goes becomes *leave out* with the note that the user decided it, and keeps its number. An entry of which only a part goes keeps its number for the rest, and what goes gets a new one. The thin things at (13.0, 28.9) and (14.6, 24.8), which the first version of this plan took for its stems, are no part of this tree; `modeller` says what they are.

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

**The last one is chosen:** `t5-*`, all nine cameras in both lights. The floor (205, 203, 200) starts at the lower edge of the side and runs outwards from there. Between 30 and 110 m from the church it fades into the horizon, so there is no line. It throws light back like (124, 117, 113). Values of 255 in *main*, afternoon:

| Place | Approved ground | With floor and paving |
| --- | --- | --- |
| right chamber, front opening | 40, 37, 36 | 40, 37, 36 |
| left chamber, side opening | 117, 113, 111 | 117, 113, 111 |
| under the cornice | 154, 147, 144 | 148, 140, 136 |
| blue foot of the front | 133, 132, 149 | 133, 131, 148 |

The cornice gets slightly darker because of the real paving. So the ground is not what makes the bell chambers dark, and nothing is changed for them. `film` hands the lower edge of the side to Blender, and colours and distances are recorded in `building.toml`. A building without such an edge has no floor and gets the pictures of today.

**No camera looks wrong with the edge.** Two are weaker than the others: in *back-right* and *back-left* the floor takes the lower quarter of the picture, and the edge rises and falls across it. Cameras that stand some metres closer would help; that is for step 7. In *back-right* the trial's floor shows soft folds, because it keeps every height of the edge far out. It has to level out within 10 m. In *left-side* and *air* the long shadow of the church lies on the floor, blue as the sky.

### 5. Two trees and the shrubs, grown by script

Tried on the tree at the right front, which goes now, but showed that it works. Branches grow step by step towards points spread in the crown (*space colonisation*), each is as thick as the twigs that it carries need, and copies of four twigs with eleven bent leaves stand on all thin branches. It took 1.1 s. Near and far it would pass for a real one at first sight (`t1-near-*`, `t1-leaf-*`). To repair: trunks have bends like a pipe, all leaves have one shape and one green, the crown of the back left tree is a ball on a pole, and there are no dead twigs and no flare at the root.

- *Instead:* Blender's own tree generator. Lost: no longer part of Blender 5.2, and it cannot fill a given crown.
- *Instead:* rules that branch again and again (L-systems). Lost: the crown comes out where the rules end and not where the scan has it.
- *Instead:* cards with a picture of leaves. Lost: the church has no pictures, and cards show from near.

The growth is plain Python with numpy and a seed, without `bpy`, so CI can test it. It lies in `rebuild/church/surroundings/` with leaves and bark, as `design-look.md` says. Two kinds: *tall tree* at the back, *light tree* on the right. The species are not certain, so no name is given.

**No check for what trees hide.** In the scan they hide up to 29 % of the church. The two that stay hide 15 % in *right-side* with the shrubs, 6 % in *back-left*, 3 % in *back-right*, 0.1 % in *main* and nothing elsewhere. Both stand where the scan has them, and the check of places already holds them there.

### 6. The ground is a table of heights

A sheet through measured heights every **half metre**, smooth between them. The table is measured by a command, `rebuild heights`, and lies as a text file in git, in millimetres. A region opens no file, so the build hands it over like outlines. Places without points stay empty in it, and the region fills them (decision 2).

- *Instead:* a throwaway script, as for the roofs. Lost: 10,000 numbers that nobody can make again or check.
- *Instead:* a few planes. Lost: 13 to 16 mm even every 2 m.

**No scanned triangle:** the sheet has its own even squares of 25 cm, finer at borders. Stones, joints and crumbs come from the material. Stairs, paths, ramp, the kerb of the bank and round mouths are bodies of their own, each measured. The sheet runs 10 to 20 cm under the church and ends there.

| Surface | How |
| --- | --- |
| Stones | a new material of the kit with a pattern of cells, whose rows follow lines that the region stores on the mesh. At the nearest film camera, *door*, a stone is 10 pixels wide, so relief from the material is enough |
| Flower shapes, borders | outlines traced from above in `outlines/ground.toml`, each flower on its own. The rows follow them |
| Patches, earth, missing stones, dark joints | outlines and soft tones as on the walls, from the first mark |
| Lawns, bank | green, dry grass and red earth where the scan has them, and tufts within 18 m of a film camera that sees them, fewer up to 30 m, none beyond. Trial: 23,000 |

- *Instead:* each stone a body. Lost: 280,000 bodies for a relief of 2 mm.
- *Instead:* the approved asphalt, because the list says so. Lost: the scan is the source, and the user wants the condition as captured.

The paving was never approved. It gets a sample beside the scan and a card in `Changes`.

**Right lawn, bank and the path above it** cannot come within 1 cm, because points lie on blades and between them. Each gets a written reason that **says how far it reaches**: 2.5 cm for the right lawn, for the others the measured value plus a fifth, at most 4 cm. A lawn 10 cm too high then still fails. A looser limit or a reason without an end would excuse any height, and *partly seen* would be untrue.

### 7. Copies for leaves and grass only

The trial has 4,200 twigs and 23,000 tufts, 2.7 million triangles, nearly as many as the church, which may have 3.2 million. Written out they would double the record, and leaves near a wall would count as that wall in the check. So:

- `site.add_copies` takes a name, an entry, the templates, and for each copy a place, a turn, a size and the number of its template. In Blender it becomes one object with points and a geometry node group.
- `church.npz` gets the templates once and the copies as numbers. `contents.triangles` skips them, `--twice` compares both.
- The check uses copies for the box of an entry and never as a surface. They are always *invented*. Weeds (164), which are *seen*, carry them on a measured patch of soil.

### 8. Seams

| Seam | Measured | To do |
| --- | --- | --- |
| Left rear door, y 27.0 | z 1.38 at x -12, 1.49 at -11.3, 1.555 at -10.85. Leaves end at 1.585 | the raised path (172) rises to the leaves. It lies 10 cm too low today and leaves a black gap |
| Right rear door, y 27.0 | 1.384 at x 10.7, 1.36 at 11.0, 1.27 at 11.5, 1.15 at 12.1. Leaves end at 1.385 | the same with 175, which has to begin at the leaves |
| Left front door | 1.21 to 1.27 before the step, whose top is at 1.33 to 1.41 | meets the step's foot at 1.15 |
| Right front door | 1.225 to 1.232 at x 10.7, 1.204 at 11.8 | meets it |
| Long walls | along x ∓11.05, left and right: y 5 1.157 and 0.973, y 14 1.321 and 1.183, y 23 1.392 and 1.228, y 32 1.599 and 1.374 | the sheet runs under them |
| Rear wing before the raised strip | y 33 1.608 and 1.373, y 39 1.802 and 1.609, y 48 2.127 and 1.954. Back wall 2.154 at x -10 to 2.013 at 10 | the same |
| Platform, steps | border 168 along y -1.4 | the lowest step stands in the paving, not on it |

The rough surroundings in `volumes.py` are corrected with them. No other region is touched. A test of the real church walks along its foot in steps of 10 cm and compares leaf and ground at the four side doors. Reason 136 waits for the ground; it and every other one that names it are measured again and removed if nothing needs them.

### 9. Budgets

Limits of the surroundings alone. Those of the church stay.

| What | Limit | From |
| --- | --- | --- |
| Triangles without copies | **450,000** | trial: ground 73,000, wood 35,000. As much ground again at borders, 150,000 for stairs, paths and railings, reserve |
| Templates, copies | 10,000 and 60,000 | trial 1,300 and 27,000 |
| Build | **20 s of their own**, beside the 90 s of the church | trial 1.6 s, without marks on the ground |
| `church.blend` | 130 MB | trial 108, the church alone 107 |
| Full check without pictures | 15 min and 10 GB, as before | |
| One film picture | 30 s with a graphics card, 5 min without, as before | trial 17 s with one |

### 10. Tests and faults

Growth, heights, the edge and reasons are tested without Blender, so CI runs them. Copies, floor, paving and seams need Blender. `test_the_empty_regions_of_the_church` goes, because no region is empty any more and `test_empty_regions_show_their_rough_shapes` proves the same with the small house.

**Deliberate faults**, one after the other at the end. Each has to be found and named: the right lawn 10 cm too high; the path before the left rear door 10 cm too low; the right middle tree 2 m further left; one flower shape left out; the turns of the grass follow the clock; one corner of the edge 1 m outside the scan.

A limit changes only by the rule of the towers (design 10 there): if a right surface fails, or if a deliberate fault passes.

### 11. What makes a picture look unreal

Each group of `modeller` goes through design 13 in `openspec/changes/archive/2026-12-27-rebuild-front/design.md`. This region adds:

| Fault | How to find it |
| --- | --- |
| Trunks like pipes, crowns like balls | *right-side*, *back-left* and *back-right* at full size |
| Leaves glow or look like plastic | against the sun, *back-left* in the afternoon |
| The edge has a spike, a mound or a step | *main*, *right-side*, and *back-right* along its whole length |
| The floor has folds, a line at the horizon, or no contact with the side | *back-right*, *straight-on*, *air* |
| Grass and earth like a camouflage; grass that ends in a line or stands like bristles | *air* overcast, *right-side* |
| The paving is a net, or its rows run through a flower | *door*, and from above at 300 pixels for each metre |
| Things float: tufts, stairs, trunks | contact shadows in *right-side* and *door* |

### 12. Order and owners

| Group | Owner | Waits for `rebuild-nave` | Time |
| --- | --- | --- | --- |
| 1 Heights and growth | `apply` | **no** | 1.5 h |
| 2 Trees by themselves | `modeller` | **no** | 2 h |
| 3 Paving and its outlines | `modeller` | **no** | 2.5 h |
| 4 Merge, tools, the user's decision | `apply` | yes | 2.5 h |
| 5 List, ground, edge, seams | `modeller` | yes | 3 h |
| 6 Surfaces, railings, plants | `modeller` | yes | 3 h |
| 7 Rounds, at most four | `modeller` | yes | 1.5 h |
| 8 Limits, faults, documents, gates | `apply` | yes | 2.5 h |

18.5 h instead of 22, and 6 h of them can be done before the merge. The times are from the commits of `rebuild-nave`. They hold for agents, one after the other, on a shared computer.

Groups 1 to 3 only add files, or touch files that `rebuild-nave` left alone, but for a few lines in `__main__.py`, `kit/samples.py` and the vocabulary, which the merge joins.

## Risks / Trade-offs

- [Trees look made] → tried, with what was still wrong. Group 2 ends with a look by the parent. The back left tree stands free against the sky in two pictures, so it gets the most care.
- [The user misses the street, or the kerbs of the lawns] → the page shows a card for each entry that went, with its reason. The street comes back with four corners.
- [The paving differs from the approved asphalt] → a sample beside the scan, and a card on the page.
- [A tenth of the ground has few or no points] → filled from beside, and listed.
- [The floor is taken for a part of the model] → it is not in the file, and the README says so.
- [`rebuild-nave` ends with other numbers than its plan] → doors and wall feet are measured again in group 5.
- [CI proves nearly none of this] → the pull request says so.
