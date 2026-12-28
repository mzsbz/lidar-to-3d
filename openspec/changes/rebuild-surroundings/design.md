# Design

## Context

See proposal.md for the reasons. The change follows the arc's [map](../../../docs/arcs/open/agent-rebuild/map.md), [design-look.md](../../../docs/arcs/open/agent-rebuild/design-look.md) and [design-blueprint-and-checks.md](../../../docs/arcs/open/agent-rebuild/design-blueprint-and-checks.md). It fills the region **surroundings**. The map fits.

The plan starts from the state in which `rebuild-nave` is merged. That change was still being built while this was written, so everything that depends on its last numbers is measured again in task 1.2.

The numbers below were measured while planning, on 2026-12-28, with throwaway scripts and trials in Blender. Scripts and pictures are in `out/church/plan-surroundings/` of the worktree. They are a start for `modeller` and not a substitute for its own work.

**The ground**

| What | Found |
| --- | --- |
| Paving | **small set stones, 5.7 to 6.5 cm from one to the next**, uneven, in curved rows, grey-brown. The flower shapes (167) are outlines of four petals, 2.2 m wide, in light stones; borders (168, 169) are bands of the same stones, 22 to 35 cm wide. The list calls it "worn asphalt", which is wrong. Only the street is asphalt; paths, ramp and stairs are concrete |
| Unevenness around a smooth surface (median) | paving 1.7 to 2.7 mm, raised paths 0.6 to 0.8, street 0.75, left lawn 8.4, bank 16, right lawn 21 |
| Points | squares of 20 cm with 100 points or more: 54 % in front, 52 % at the sides, 20 % behind the church. Without any trust: 24, 22 and 43 % |
| End of the scan | x -18 to 19.6, y -12.6 to 57. Eight of nine film cameras stand outside of it, all but *door* |

A table of heights was fitted to half of the points and tested on the other half. Median in mm, and the share within 2 cm:

| Place | every 0.25 m | 0.5 m | 1 m | 2 m |
| --- | --- | --- | --- | --- |
| forecourt right, left | 1.3 and 3.1 | 2.1 and 4.1 (100 and 91 %) | 5.0 and 7.3 | 13.2 and 11.6 |
| beside the church, right and left | 1.6 and 1.5 | 3.1 and 2.6 (99 and 98 %) | 7.3 and 4.7 | 16.2 and 9.3 |
| behind the church | 1.1 | 1.7 (98 %) | 2.2 | 2.7 |
| raised paths, left and right | 0.9 and 1.5 | 2.6 and 4.5 (97 and 95 %) | 4.4 and 8.6 | 8.4 and 16.4 |
| left lawn | 6.2 | 7.3 (87 %) | 9.5 | 12.3 |
| **right lawn, bank, path above the bank** | 16.5, 25.7, 23.3 | **17.9, 32, 25.5** (54, 36, 42 %) | 19.3, 44, 27.4 | 21.4, 74, 28 |

**Trees.** The scan shows leaves and branches well. The one at the right front has its trunk at (16.83, 2.91), 0.3 m thick, a fork at 2.2 m and a wide, dense crown of hanging, pointed leaves 10 to 14 cm long. The trunks of both left trees stand at x -18 or farther out, where the scan ends.

**What each film camera sees.** The first two columns are the share of the church that the scanned trees hide, the third that of the new trees in the trial.

| Camera | Hidden in the scan | of front and towers | Hidden in the trial | Share of the picture that is ground | of it scanned | Nearest ground |
| --- | --- | --- | --- | --- | --- | --- |
| main | 14.1 % | 3.0 % | 14.7 % (2.9 %) | 18 % | 23 % | 14.8 m |
| straight-on | 0 | 0 | 0 | 11 % | 36 % | 60.8 m |
| right-side | 27.1 % | | 11.2 % | 23 % | 38 % | 6.4 m |
| door | 0 | 0 | 0 | 7 % | 96 % | 7.7 m |
| belfry | 0 | 0 | 0 | 28 % | 0 | 67 m |
| air | 1.9 % | 0.1 % | 3.1 % (0.4 %) | 72 % | 20 % | 50.9 m |
| left-side | 14.8 % | | **20.5 %** | 23 % | 26 % | 6.4 m |
| back-right | 29.2 % | | 18.5 % | 31 % | 19 % | 5.9 m |
| back-left | 13.3 % | | 9.3 % | 30 % | 22 % | 6.0 m |

So in *main*, *left-side*, *air* and at the back, three quarters or more of the ground in the picture have to be invented. It is no backdrop but part of the work.

## Goals / Non-Goals

**Goals:**

- All nine pictures look like a place, and none shows where the scan ends.
- What was measured stays apart from what was invented, in the file, on the list and in the check.
- The church stays the subject: trees and land never hide or outshine it.

**Non-Goals:**

- The real town around the church. What stood there is not in the scan, and a guess would be taken for the truth.
- Leaves and grass that move, seasons, and other light.
- A change of cameras, sun or exposure. That belongs to step 7.

## Decisions

### 1. No stop for the user

As in the regions before. `modeller` decides by the scan and the agreed design, and the last group writes the decisions into a dated document. Decided in planning, in the user's place:

| Question | Decision | Reason |
| --- | --- | --- |
| What the forecourt is made of | set stones. 162, 165 and 166 are corrected, and the page shows a card for each | the points and the colours show single stones, everywhere but on the street |
| Kinds of trees | three: *round street tree* (right front, both left ones), *light tree* (both in the middle of the right side), *tall tree* (both behind) | that is what the crowns, leaves and trunks of the scan show. The species are not certain, so no name is given |
| Trunks of both left trees | just outside the scan, x -18.3 and -18.0 | the crowns are cut off there, and nothing shows the trunks |
| Small palms behind the church | left out, as entry 207 has them | the approved list has seven trees and two groups of shrubs. A palm would need a builder of its own for something that hides the back wall |
| The lantern on a white pole at the right side, y 26.5 | left out, as all poles. 194 gets its place if it lacks it | the user left out poles |
| Car, people and bins hide pieces of the ground | the ground goes on below them, from what lies beside them, and that piece is *partly seen* | there is no other source |

### 2. A tree is grown by script

Greatest risk of the change, so it was tried first. In the trial, branches grow step by step towards points that are spread in the crown (*space colonisation*), each branch is as thick as the twigs that it carries need, and copies of four twigs with eleven bent leaves each stand on all thin branches.

| | The tree at the right front |
| --- | --- |
| Time to grow | 1.1 s |
| Wood | 51,000 triangles |
| Leaves | 74,000, as 6,700 copies of twigs with 200 triangles, so 1.3 million triangles that are seen and 800 that are stored |
| Six trees together | 249,000 triangles of wood, 31,000 twigs, 6.2 million triangles seen |

Pictures: `t1-near-*`, `t1-leaf-*`, `t3-main-*`. Near and far the tree would pass for a real one at first sight. What has to become better: the lowest part of the trunk has bends like a pipe, all trees have leaves of one shape and one green, crowns are too even, and there are no dead twigs and no flare at the root.

- *Instead:* Blender's own tree generator. Lost: it is no longer part of Blender 5.2 and would have to be downloaded, and it cannot fill a given crown.
- *Instead:* rules that branch again and again (L-systems). Lost: the crown comes out where the rules end and not where the scan has it.
- *Instead:* leaves as real triangles. Lost: 6 million triangles in the record and the check.
- *Instead:* cards with a picture of leaves. Lost: the church has no pictures, and cards show from near.

The growth itself is plain Python with numpy and a seed, in a file without `bpy`, so that CI can test it. It lies in `rebuild/church/surroundings/` with leaves and bark, as `design-look.md` says, because no other region needs it. The first tree is built as a group of its own, and the other trees only after the parent has seen it.

### 3. Trees and cameras

**The cameras stay, and the trees make room.** The recorded share of each film camera is the one of the scan in the table above, and a new tree may add one hundredth at most, since points undercount leaves. In the trial two cameras are above that: *left-side* by 4.7, *air* by 0.2. So the crown of the left middle tree gets as open as in the scan, or its branches towards the church are shorter.

From *main* the front is free but for 3 % at the right tower, as in the scan. The tree at the right front throws a shadow of leaves on the right tower in the afternoon. It stays: the sun and the tree both stand where they were settled, it makes the light look real, and it covers neither the door nor the middle of the front.

- *Instead:* move cameras. Lost: they are approved, and earlier pictures could no longer be compared.
- *Instead:* leave out the tree at the right front, or move it. Lost: the user wants new trees where the scanned ones stood, and it hides mostly the nave.

### 4. Beyond the scan: land that goes on

Both ways were built and drawn from all nine film cameras: `t3-*`, and `t2-land-*` as a first try, against `t2-base-*`.

| | Land that goes on, groups of trees at the horizon | A base with a clean edge, like a model |
| --- | --- | --- |
| *main* | looks like a place. The eye stays at the church | the church stands on a slab, whose edge runs through the picture below it |
| *air* | the church lies in a clearing. The first try had trees like balls without trunks, which looked like a toy; grown trees with shrubs below solved it | a large part of the picture is the flat shadow of slab and church on an empty floor |
| *straight-on*, *belfry* | horizon where one expects it | a grey plain up to the sky |
| Cameras on the sides and at the back | they stand on it | they would stand beside the slab and look over its edge |
| Honest | invented, so it has to be marked | nothing is invented |
| Cost | a few seconds more to build, 5,000 far trees as copies, about 3 s more for each picture | nothing |

**Land that goes on wins.** The user wants a cinematic picture, eight of nine cameras stand beyond the scan, and a slab says "model" in their pictures. The one advantage of the slab, that nothing is invented, is kept by the marks and by a part of the file that can be switched off.

- *Considered, not tried:* a low wall around the forecourt. Lost: a wall is a thing that somebody could take for a real one, and nothing in the scan has one.
- *Considered, not tried:* haze that swallows the distance. Lost: it changes the light on the church, which is approved.

Rules for it:

- **The street** goes on to both sides, 7 m wide, with the same kerb on its far side, and ends behind trees. **The paving** goes on 3 to 6 m beyond the scan and breaks up into earth and grass along an uneven line, not along the edge of the scan.
- **Land:** short grass, dry and green, with red earth between, less even than in the trial. It follows the slope of the measured ground and levels out within 15 m. It reaches 900 m, because *air* looks over some 400 m of it.
- **Trees beyond** stand in loose groups with open land between, in at least eight shapes and three sizes, with few, large, opaque leaves (decision 12), darker and greyer than the seven near ones, with shrubs below them, so that no sky shows between trunks.
- **None in the way:** none between a film camera and the church. Towards the sun, right front, a tree of height h stands at least h / tan 13° from the church, which is 52 m for 12 m. The trial kept that side empty, and *right-side* and *left-side* look along it to a bare line. So low groups stand there from 60 m on.
- **Behind the spires in *air*** lies open land, 100 to 300 m away. In the trial the rods and vanes vanished before dark trees.
- **Nothing recognisable:** no house, no wall, no pole, no field in rows.

It stands on the list as new entries, all *invented*: land beyond the scan, trees beyond, shrubs beyond. Their boxes have their middle on the forecourt, so that the list's own tests hold.

### 5. The ground is a table of heights

A sheet through measured heights every **half metre**, smooth between them. That meets the limit on everything that is paved. Finer places only follow noise; every metre leaves the paths at 4.4 to 8.6 mm and the corners at walls rounded. The nave's roof has the same kind of table.

The table is measured by a command, `rebuild heights`, and lies as a text file in git, 75 by 140 places, in millimetres. A region opens no file, so the build hands it over like outlines. Places without points stay empty in it, and the region fills them from what lies beside them.

- *Instead:* a throwaway script, as for the roofs. Lost: 10,000 numbers that nobody can make again or check.
- *Instead:* a few planes. Lost: 13 to 16 mm even every 2 m.

**No scanned triangle:** the sheet has its own even squares of 25 cm, finer at borders. Stones, joints and crumbs come from the material. That is the rule by which roofs and walls were built.

Kerbs, stairs, paths, ramp, bank edge and round mouths are bodies of their own, each measured. The sheet runs under them and 10 to 20 cm under the church, and ends there.

### 6. Paving, asphalt, earth

| Thing | How |
| --- | --- |
| Stones | a material of the kit with a pattern of cells, whose rows follow lines that the region stores on the mesh. At the nearest film camera, *door*, a stone is 10 pixels wide, so relief from the material is enough |
| Flower shapes, borders | outlines traced from above in `outlines/ground.toml`, each of the seven on its own: some petals are worn or covered. The rows follow them |
| Patches, earth, missing stones, dark joints | outlines and soft tones as on the walls, from the first mark |
| Street | the kit's asphalt, with its concrete gutter, joints and the dent in the kerb (170, 171) |
| Weeds (164) | small plants as copies on their four places |

- *Instead:* each stone a body. Lost: 1,000 m² with 280 stones each are 280,000 bodies, for a relief of 2 mm.
- *Instead:* the approved asphalt everywhere, because the list says so. Lost: the scan is the source, and the user wants the condition as captured.

The look of the paving is new and was never approved. It gets a sample beside the scan, and the user sees it as a card in `Changes` and on the finished church.

### 7. Lawns and grass

The scan's points lie on blades and between them, so on the right lawn, the bank and the path above it (181, 182, 187) no clean surface can come within 1 cm: even a table every 10 cm leaves 16 to 23 mm. Their entries get a written reason. **The reason says how far it reaches**: 2.5 cm for the right lawn, and for the other two the measured value plus a fifth, at most 4 cm. A lawn that is laid 10 cm too high then still fails.

- *Instead:* a looser limit for grass. Not allowed, and it would hold for everything.
- *Instead:* a reason without an end, as today. Lost: it would excuse any height. The nave refused such a reason for its roofs for the same cause.
- *Instead:* call the lawns *partly seen* or *invented*. Lost: they are seen.

The surface goes through the middle of the points of each square, which the report proves with the mean difference for each square metre.

**Blades.** A blade is 4 mm wide. From 6 m, the nearest ground of four cameras, it is about one pixel, from 15 m a third, from 60 m a sixth. So tufts of 16 blades stand within 18 m of a film camera where it sees them, get fewer up to 30 m, and end there; beyond, the material does it alone. In the trial 70,000 tufts were 5.6 million triangles to the eye and 480 in the file, and *right-side* and *back-right* gained most of all by them. Growth is patchy as in the scan, with bare red earth between.

### 8. Copies

Today the build writes every copy as triangles of its own. The trial would have written some 130 million. So:

- `site.add_copies` takes a name, an entry, the templates, and for each copy a place, a turn, a size and the number of its template. In Blender it becomes one object with points and a geometry node group.
- `church.npz` gets the templates once, and the copies as numbers. `contents.triangles` skips them.
- The check uses them for the box of an entry and for what trees hide (decision 3), and never as a surface. So a cloud of leaves cannot make a missing wall look near.
- `--twice` compares both.
- Copies are always *invented*. Weeds, whose entry is *seen*, carry them as a detail below a measured patch of soil.

### 9. What lies beyond is kept apart

`site.beyond` is a second place to hand things over, with a top collection of its own, *Beyond the scan*. Only *invented* is accepted there. The check leaves these parts out of distances, thin surfaces and closed rooms: land that rises behind the church would stop a ray that leaves a room and so hide a hole. The comparison pictures leave them out too, since their cameras stand outside and would see only far trees.

### 10. Seams

Heights measured again on 2026-12-28. They agree within 1 cm with what the nave measured.

| Seam | Measured | To do |
| --- | --- | --- |
| Left rear door, y 27.0 | z 1.38 at x -12, 1.45 at -11.6, 1.49 at -11.3, 1.52 at -11.1, 1.555 at -10.85, 1.557 at -10.75. Leaves end at 1.585 | the raised path (172) rises to the leaves. It lies 10 cm too low today and leaves a black gap |
| Right rear door, y 27.0 | 1.384 at x 10.7, 1.373 at 10.9, 1.36 at 11.0, 1.33 at 11.2, 1.27 at 11.5, 1.21 at 11.8, 1.15 at 12.1. Leaves end at 1.385 | the same with 175, which has to begin at the leaves |
| Left front door | 1.21 to 1.27 before the step, whose top is at 1.33 to 1.41 | meets the step's foot at 1.15 |
| Right front door | 1.225 to 1.232 at x 10.7, 1.204 at 11.8 | meets it |
| Long walls | along x ∓11.05, left and right: y 5 1.157 and 0.973, y 14 1.321 and 1.183, y 23 1.392 and 1.228, y 32 1.599 and 1.374 | the sheet runs under them |
| Rear wing before the raised strip | y 33 1.608 and 1.373, y 39 1.802 and 1.609, y 48 2.127 and 1.954. Back wall 2.154 at x -10 to 2.013 at 10 | the same |
| Platform, steps | border 168 along y -1.4 | the lowest step stands in the paving, not on it |

The rough numbers of the surroundings in `volumes.py` are corrected with them. No other region is touched. If one has to be, that is reported to the parent.

**Proof:** a test of the real church walks along its foot in steps of 10 cm, and at the four side doors compares leaf and ground.

### 11. Light that the ground throws back

The bell chambers look dark from the forecourt, and the towers wanted that looked at again. Same place in *main*, in the afternoon, values of 255:

| Place | Rough light ground | Finished ground (trial) |
| --- | --- | --- |
| right chamber, front opening | 40, 37, 36 | 42, 38, 35 |
| left chamber, side opening | 117, 113, 111 | 118, 114, 110 |
| under the cornice | 154, 147, 144 | 148, 139, 135 |
| blue foot of the front | 133, 132, 149 | 121, 120, 139 |

**The ground is not what makes the chambers dark**, and nothing is changed for them here. What it does change: the foot of the front gets some 9 % darker, because real paving throws back less than the white sheet of the pictures that the user approved. That is right and stays. Both go into `design-look.md` for step 7, which owns the light.

Reason 136 says that 591 of 1,049 points of the raised strip's end lie on ground that is not built yet. After group 2 it is measured again and removed if nothing needs it, and so is every other reason that names the ground.

### 12. Budgets

The surroundings have limits of their own. Those of the church stay as they are, 3.2 million triangles.

| What | Limit | From |
| --- | --- | --- |
| Triangles of the surroundings, without copies | **800,000** | sheet 85,000 and as much again at borders, kerbs, stairs and railings 150,000, wood 300,000 (trial 249,000), land beyond 50,000, shrubs and reserve |
| Templates | 250,000 | trial about 155,000, mostly eight far trees and five shrubs |
| Copies | 200,000 | trial 113,000: 31,000 twigs, 5,000 far trees, 7,600 shrubs, 70,000 tufts |
| Triangles with all copies | reported, not limited | trial about 130 million. A renderer keeps each template once, so the number costs hardly anything: 4.8 GB at the peak for the whole scene |
| `church.blend` | 150 MB | trial 120 MB, of which the church is 107 |
| Build: the church without surroundings | 90 s, as before | |
| Build: the surroundings | **30 s of their own** | trial 6 s for all trees, land and tufts, without marks on the ground |
| Full check without pictures | 15 min and 10 GB, as before | the ground is plain and has no copies |
| One film picture | 30 s with a graphics card, 5 min without, as before | with a card 21 s. Without: 302 s in the trial, 273 s with half as many, larger and opaque leaves on the far trees and shrubs, where *main* looks the same. The church with one tree takes 224 s |

The build limit is split and not raised. If the whole still stays below 90 s, that is written down, and the limit of the whole goes back to 90 s. For that `build` prints the seconds of each region.

### 13. What a reader of the output finds

Everything goes into every output that `build` writes, and nothing is written twice:

- `church.blend`: collections for each region, below *Surroundings* one each for ground, trees and grass, and *Beyond the scan* apart. Each can be switched off, and then the church stands alone.
- `church.npz` and `church.json`: all parts, the templates once, the places of the copies, and a mark on what lies beyond.

A switch for a build without trees lost: two kinds of church file, and nobody would know which one a picture shows. The README says how to switch a collection off.

### 14. Tests and checks

| What | Where | Needs |
| --- | --- | --- |
| Growing a tree: connected, thinner outwards, inside its crown, same for a seed | `tests/test_rebuild_trees.py` | nothing, so CI runs it |
| Places of far trees: shadows, free lines of sight | `tests/test_rebuild_church.py` | nothing |
| Heights, reasons with an end | `test_rebuild_points.py`, `test_rebuild_checks.py`, `test_rebuild_parts.py` | nothing |
| Copies, beyond, comparison pictures, paving | `test_rebuild_assembly.py`, `test_rebuild_kit.py` | Blender |
| Seams, budgets, every entry as often as it has places | `test_rebuild_church.py` | Blender |
| Hidden share, end of the ground, distances | `rebuild check` | the church file, and the scan for distances |

`test_the_empty_regions_of_the_church` fails when the last region builds something, since no empty one is left. It goes, because `test_empty_regions_show_their_rough_shapes` proves the same with the small house.

**Deliberate faults**, one after the other at the end. Each has to be found and named:

1. The right lawn lies 10 cm too high.
2. The path before the left rear door lies 10 cm too low.
3. The tree at the right front stands 4 m further left.
4. One flower shape is left out.
5. The turns of the grass follow the clock.
6. The land beyond ends after 60 m.

A limit changes only by the rule of the towers (design 10 there): if a right surface fails, or if a deliberate fault passes.

### 15. What makes a picture look unreal

Each group of `modeller` goes through the table of the front, design 13 in `openspec/changes/archive/2026-12-27-rebuild-front/design.md`. This region adds:

| Fault | How to find it |
| --- | --- |
| Trees are copies of each other | both left ones beside each other; the far ones in *air* and *belfry* |
| Trunks like pipes, crowns like balls | *right-side* and *main* at full size |
| Leaves glow or look like plastic | against the sun, *back-left* and *left-side* in the afternoon |
| One sees where the scan ends | *air* and *main*: colour, grain and height across that line |
| Spots of grass and earth like a camouflage | *air*, overcast. The trial has it |
| Grass ends in a line, or stands like bristles | *right-side*, *back-left* |
| The paving is a net, or its rows run through a flower | *door*, and from above at 300 pixels for each metre |
| Things float: tufts, kerbs, trunks | contact shadows in *right-side* and *door* |
| The land is more interesting than the church | every picture, made small |

### 16. Order and owners

| Group | Owner | Why there | Time |
| --- | --- | --- | --- |
| 1 Merge, tools | `apply` | without copies and *beyond* no tree can be handed over | 2 h |
| 2 List, heights, ground and seams | `modeller` | biggest shape first. A region with one part shows no rough ground any more | 3 h |
| 3 One tree | `modeller` | the greatest risk. The parent looks at it before group 5 | 2 h |
| 4 Paving, street, concrete, railings | `modeller` | the largest seen surface | 4 h |
| 5 Other trees, shrubs, lawns, grass | `modeller` | | 3 h |
| 6 Beyond the scan | `modeller` | needs the edge of the finished ground | 2 h |
| 7 Rounds, at most six | `modeller` | joins everything | 3 h |
| 8 Limits, faults, documents, gates | `apply` | | 3 h |

The times are from the commits of `rebuild-nave`, whose tools took 1 h, and whose groups of `modeller` took 2 to 5 h each. They hold for agents, one after the other, and include waiting for a shared computer.

Between groups run `ruff`, `pyright`, the tests of the touched files and `build --twice`. The full gates run once, in group 8.

## Risks / Trade-offs

- [Trees look made] → tried already, with what was still wrong. One tree first, and the parent decides before the others. If it fails there, the crowns get thinner and the trees fewer leaves near cameras; the user's wish for trees stays.
- [Three quarters of the ground in most pictures are invented] → marks, entries, a collection that can be switched off, and no building. The page and the dated document say it plainly.
- [The user sees a forest where a town is] → land and trees are neutral on purpose. If they want something else there, only `site.beyond` changes.
- [The paving differs from the approved asphalt] → a sample beside the scan, and a card on the page.
- [Points on grass] → a reason that ends at a number, and fault 1.
- [A quarter of the ground has no points] → filled from its edges, *partly seen* where a thing stood on it, and listed.
- [Without a graphics card a picture takes too long] → the trial needed 302 s, just above the limit. Far leaves are opaque, larger and fewer from the start, which gave 273 s. If a picture still gets above 5 min, fewer far trees come next. The limit stays.
- [The build gets above 90 s with `rebuild-nave`] → measured in task 1.2, before anything is added.
- [`rebuild-nave` ends with other numbers than its plan] → doors and wall feet are measured again in group 2.
- [CI proves nearly none of this] → the pull request says so.
