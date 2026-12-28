# Design

## Context

Region of [the map](../../../../docs/architecture/church-rebuild.md): the kit, and what it needs in the shared tools. The rules of the look are in [design-look.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md); this document settles how the code does it.

Material to learn from is in the main checkout, read only: `out/look-sitting/` (the study of the red wall, the lights and cameras) and `out/tower-test/run_2/scripts/` (`materials.py`, `meshkit.py`). Both are throwaway code: take over what works and write it anew.

Looked at while planning, on 2026-12-26:

| What | Result |
| --- | --- |
| The study's wall | It reads its outlines from two PNG files. The build refuses every image, so this way is closed |
| The list | 25 windows with frames in three regions, 7 round windows in three regions, 13 balconies of one kind in two regions, 4 side doors, 14 entries of mouldings and cornices in four regions, 4 tiled roofs in two regions |
| `assembly.differences` | It compares triangles and materials, and not what is stored on a mesh |
| `reviewed` in `parts.toml` | The build only asks whether there is a day. The page binds an approval to the version of the list, and with `--since` asks again for what changed |
| Entries that are colour only (3, 80, 85, 86, 212, 213) | `check` wants a part with faces at each of their places |

Tried on 2026-12-26 in Blender 5.2.3, with the 10 outlines (913 points) of the study's 5.1 by 4.6 m, stored on the mesh as in decision 2:

| What | Result |
| --- | --- |
| Cells of 2 cm near the outlines, larger elsewhere | 23,402 faces, 2 s |
| Where the mesh puts the edge, against the outline | median 0.5 mm, 95 % within 3.4 mm, at most 6.2 mm |
| The repairs cut off as an object of their own, drawn with the wall's material | no seam in a straight-on picture of 210 pixels for each metre |
| Two runs | equal, bit for bit |
| Ten times as many outlines on 25.5 by 9.1 m, about one long wall of the nave | 242,491 faces, but 142 to 147 s, because every corner was compared with every edge |

Not tried: uneven walls, cracks, tones, and soft edges.

## Goals / Non-Goals

**Goals:**

- A region gets a wall with its real marks by naming the wall, the material and the outlines.
- The user judges the red wall, and later the whole kit, before a region depends on it.
- Tools are tested. Looks are judged in pictures, by the modeller and by the user.

**Non-Goals:**

- Any region, and the outlines of any wall but the sample. Ticking off entry 212 on the real nave is the nave's work.
- Leaves and bark, ground beyond the scan, the horizon: the sitting on the surroundings.
- Baking, a real-time version, a GPU as a requirement.
- Stains on white walls proposed by a program. The study only tried hue, on red. The front has few such marks, and they are drawn by hand.
- Views from the scan's own points (#50).

## Decisions

### 1. The file of outlines

`rebuild/church/outlines/<wall>.toml`, read by `rebuild/outlines.py` without `bpy`:

```toml
side = "right"                # seen from here; points are y, z for left and right, x, z for
                              # front and back, x, y for top
[[outline]]
number = 1                    # within this file, for talking about it
kind = "repair"               # or "faded", "stain", "writing", "crack"
entry = 212
place = 3                     # which place of the entry, from 1. Optional
seen = "seen"
tone = 0.4                    # 0 dark to 1 light. Optional, else from the number
edge = 0.2                    # 0 sharp to 1 soft. Optional
points = [[20.11, 6.42], [20.31, 6.40], [20.35, 6.18]]
holes = []                    # optional
```

A crack, and a stroke of writing if that is easier, has `line` and `width` instead of `points`.

- **Coordinates of the building**, not of a picture, so a number can be compared with a section and with the parts list.
- **No key for a colour.** Colours belong to the material, and tone is one number for a whole outline. With the smallest size of 3 cm, the file cannot become a stored picture.
- **`place`** joins the outlines that one box of the list stands for. All outlines of one place need the same `seen`. Without it an outline is a thing of its own, and `check` says that the list has no place for it.
- `kind` is a closed vocabulary and pinned in `tests/test_vocabularies.py`.

### 2. A wall carries its outlines on its mesh

`for_blender/marks.py` puts outlines on an object that a region has shaped already:

1. Faces that look towards `side` and lie near an outline are divided until their edges are at most 2 cm long, by default. No corner moves. Only the long sides of a face are cut, and after each round the new sides inside an old face are laid so that the triangles are well shaped (Delaunay). Halving all sides kept the proportions: strips of 5.09 m by 10 cm gave 3.1 million triangles where squares gave 0.44 million.
2. For each kind the mesh stores one value at every corner: how far inside the nearest outline it is, plus 10 cm, and never below 0. So 0.10 is the edge, and 0 is far outside. Tone and softness of the nearest outline are stored beside it.
3. The faces inside an outline become an object of their own, with the same material. The region hands it over with the outline's entry and mark.
4. A crack becomes a narrow dark strip half a millimetre in front of the wall, which follows it.

The material reads the values and mixes repair and wall at 0.10, with a frayed edge from noise. Wall and repair compute the same thing at their border, so there is no seam.

- **Why 0 for none:** Blender gives 0 to a material that asks for a value which the mesh does not have. A plain distance would show an edge everywhere on a wall without outlines.
- **Why a part of its own:** the list has numbers for repairs, stripes and stains, and an invented repair on a seen wall needs its own mark. With parts, `check` works as it is.
- **Why a crack is a strip:** it is thinner than any sensible cell, and the value between two corners would miss it.
- **The nearest edge** is looked for only among outlines whose box is near, because the plain way took more than two minutes for one wall. The arithmetic is NumPy in `outlines.py`, so CI tests it.

| Alternative | Why it lost |
| --- | --- |
| Draw the outlines into an image when the church is built | It needs an exception to "no image at all", the one check that proves that nothing of the scan is in the church |
| Outlines as nodes of the material | Hundreds of points on each wall mean thousands of nodes |
| Repairs as separate sheets in front of the wall | They have to follow every unevenness and ledge, and need transparent edges |
| Cut the outlines into the mesh exactly | Sharp, but it needs flat walls, and the edge is frayed anyway |

### 3. The rule for region scripts, reworded

`rebuild/README.md` says that a region loads no files and sees nothing of the scan. Outlines are read from a file and come from the scan, so the text changes openly:

- *It opens no file itself. The build has read and checked the outlines of the walls and gives them as `site.outlines("nave-right")`. They are in `church/outlines/`, in git.*
- *It sees nothing of the scan. Sizes are numbers, measured before: in the script, in the volumes, or as outlines. A program may propose an outline; whoever models has looked at it beside the scan before it is recorded.*
- *No image, not even one that the script draws itself.*

The church still comes out the same every time, because the outlines are in git. So that this is proven, `church.json` gets for each part a hash of every value stored on its mesh, and `differences` compares them.

`.claude/agents/modeller.md` says "no colours read from it by a script. You look at it and write numbers." It is changed to allow proposed outlines that were looked at, and a colour that a command prints and the modeller decides on. The file is this project's own and not synced. A running session keeps the definition it started with, so the parent repeats the new sentences when it hands over a group.

### 4. Proposing and looking

- `python -m rebuild trace --side right --box …` draws the view, compares the hue of each place with that of the wall around it, as in the study, and writes a proposal and a picture to `out/church/outlines/`. For each outline it prints the size and the median colours inside and around it. It never writes into `rebuild/church/`.
- `python -m rebuild outlines FILE` draws a recorded or proposed file: the scan alone on the left, with outlines and numbers on the right.

The modeller copies what is right, corrects points, adds what was missed and leaves out shadows. In the study some large repairs were missed and a shadow edge was taken for one.

### 5. The kit

`rebuild/church/kit/` imports `bpy`. The design rule in `openspec/config.yaml` is extended to it. It belongs to the church, because its colours and profiles do. General tools stay in `rebuild/`: `shapes.py` (swept profile, tube; NumPy only, tested in CI) and `for_blender/nodes.py` (short notation for nodes).

**Materials** are asked for by name, `kit.material(Material.RED_PLASTER)`, and made once for each file. The names are a closed list in a file without `bpy`, and each joins it together with its material and sample, so that no test is red during the stop. In the end they are: red, white, blue and cream plaster; cement; sandstone; roof tile; painted wood, whole or flaked; painted metal in white, blue and rusty; bare metal; bronze; clear, dark and coloured glass; asphalt; earth; grass. Repair mortar is no name of its own, because it is part of every plaster (decision 2). The four plasters share one recipe with different colours and wear, which is why the red one comes first.

**Builders:** those that more than one region needs, or that repeat within one.

| Builder | Entries | Why |
| --- | --- | --- |
| Window with frame, flat or arched | 19, 20, 91, 92, 128, 129, 131, 132 | 25 pieces in three regions. Panes and bars are given as lines |
| Round window with ring | 43, 102, 156 | 7 pieces in three regions |
| Balcony: slab, spout, bulging railing | 21 to 23, 93 to 95 | 13 pieces of one kind, and the hardest repeated shape |
| Door: leaves of boards with raised strips, arched frame, fan | 13, 96 to 98 | Four side doors. The main door has two like leaves with diamonds, which the front builds with the same leaf |
| Moulding along a path | 25, 27, 45, 47, 55, 59, 103, 104, 123, 124, 144, 145, 152, 154 | Four regions. By their heights, those of front and towers continue each other |
| Tiled roof with ridge | 108, 109, 141, 149, 151 | Four roofs in two regions |

A tube is a shape and no builder. Railings, drain pipes, rods and conductors use it.

Left to their regions, because only one has them: bells, clock, toothed corners, belfry openings, the sandstone frame, iron bars. The low walls with their piers are boxes with a moulding.

A builder returns objects in its own hierarchy. The region hands them over with entry and mark, as it does with everything.

### 6. Samples

`kit/samples.py` lists the samples: name, title, the function that builds it, a camera, and for a copied place its view. `python -m rebuild samples` builds them all into `out/church/samples/samples.blend`, each in its own collection, and draws each alone in both lights. `--only NAME` draws some, and `--twice` compares two builds. The checks for images, links and leftover objects move out of `build.py` into a module that both use.

The sheet is 1080 pixels wide, overcast on the left, late afternoon on the right. A copied place gets a row above it: the scan on the left, the sample from the same camera in the overcast light on the right.

A region cannot serve as the place for a sample: its first part replaces the rough shapes of the whole region.

The sample of the red wall is `side = right`, y 18.71 to 23.80, z 2.04 to 6.61, the crop of the study. It stands at its true place, so that its outlines are the real ones and can stay when the nave is built.

### 7. Film pictures

`python -m rebuild film [--only NAME ...] [--light afternoon|overcast]` draws `church.blend` to `out/church/film/`. The cameras are `[[film]]` tables in `building.toml`, optional for a building, with the values of the design document at 1920 by 1080. `Light` gets two words.

- **Late afternoon:** sun from direction (1, -0.42), 13 degrees high, warm; a computed sky; Blender's AgX with high contrast, 0.7 stops darker. The strengths of `out/look-sitting/light.py` were the starting point, with medium high contrast and no change of exposure. That turned the red wall into pale salmon, because AgX bleaches what is bright. Changed one at a time on 2026-12-26: less exposure brought the red back (209, 155, 128 to 175, 112, 77 with one stop), half the sun did so in part, the choice of contrast hardly did, and without AgX the white parts burnt out. The paint is not the cause: a house in one plain red turned just as pale. Less exposure alone made white plaster grey, which the higher contrast answers.
- **Overcast:** a neutral white sky with a weak, wide sun, and the plain *Standard* view instead of AgX. AgX bends colours, and the scan's pictures are drawn in *Standard* too, so only this way can the two be laid side by side. The study used AgX and a bluish sky here; its picture will look slightly different.
- View and background are set for each picture, because comparison pictures in the same run need the old ones. On the processor such a picture equals the one drawn alone, value for value. On a GPU that cannot be asked for: tried on 2026-12-26 with a front view of 1,180 by 1,200 pixels, two pictures that were both drawn alone differed in 10 to 49 of 5.7 million values, by 1 of 255. The likely reason is that a GPU adds up the light in no fixed order. Neither turning off dithering nor fewer paths at a time changed it.
- Noise is removed with OpenImageDenoise, which works on a processor. The GPU is used when there is one, as before.

### 8. Entry 13 and the approval

`seen` becomes *partly seen*, and the note says what the scan shows: two leaves swung inwards, the left one seen from top to bottom, the right one in part; the heights and widths of the table in `design-look.md`; white from the user; built closed. The user decided on 2026-12-26 that this white is the same slightly aged paint as on the side doors. The places stay, because they are those of the closed door. A closed door has no points of the scan, which *partly seen* allows.

**`reviewed = 2026-12-26` stays.** On that day the user reviewed the list, and asked for this correction. The build only asks whether there is a day, so nothing is blocked. The page's approval belongs to the old version of the list, so the page made with `--since` shows this one card and asks again. Only when the user has approved the changed list does the parent write that day. No agent does.

### 9. Order, owners, and the stop

| Group | Owner | May go on while the user has not judged the red wall |
| --- | --- | --- |
| 1 to 4. Entry 13, outlines, lights, samples | `apply` | comes before |
| 5. The red wall | `modeller` | comes before |
| 6. **The user judges the red wall** | parent | **the stop** |
| 7. Shapes | `apply` | yes |
| 8. Builders, and materials that are no plaster | `modeller` | yes |
| 9. White, blue and cream plaster | `modeller` | **no** |
| 10. The sheet | `modeller` | **no** |
| 11. The user judges the kit | parent | **no** |
| 12. Whole-change check | `apply` | **no** |

While waiting, nothing may use the plaster recipe: no other plaster, no wall longer than the sample, no region. Builders that need plaster in their samples, such as a moulding, use plain white until group 9. The change is not archived and gets no pull request.

The user's words and the day go into a dated entry in `design-look.md`. Groups 9 to 12 begin only when that entry says that the wall is accepted. If the user wants something else, the parent hands group 5 back with their words, and group 6 is repeated. If they reject the approach and not the picture, the plan stops and the question goes back to the design document.

One agent works at a time, as the map decided.

### 10. Tests

| What | How |
| --- | --- |
| Reading outlines, distance, proposing on a generated picture, pixel of a point | plain tests, in CI |
| Swept profiles and tubes: closed, facing outwards, to measure, mitred | plain tests, in CI |
| Film cameras in `building.toml`, names of materials and lights, the kit reads no region | plain tests, in CI |
| The size and layout of the sheet | plain tests on generated pictures, in CI |
| Outlines on a mesh, the lights, `samples`, each builder's size, no image, equal twice | `@pytest.mark.blender`, on this machine |
| Whether it looks right | nobody's test: the modeller compares each picture with the scan and writes down what differs, and the user decides |

The small house gets a file of outlines and a film camera. No test reads the scan.

## Risks / Trade-offs

- [The red wall is not accepted] → It comes before everything that builds on it, and shapes and builders do not depend on it.
- [A sample of 5 by 4.6 m says little about a wall of 27 m, and the trial's large walls were too even] → The recipe varies over metres as well as centimetres, and the front is judged by the user before the nave. The first long wall can still show repetition.
- [A long wall has some 240,000 faces near its outlines] → The better tower had 960,532 triangles. The size of the cells is a parameter.
- [A program's outline is accepted without a look] → The modeller reports for each outline whether it was proposed, corrected or drawn, and the picture shows all of them.
- [Colours chosen by eye are off, because the scan's own are] → Judged in the overcast light beside places without glare, and by the user.
- [Blender tests do not run in CI] → As before: they run in the local gates before the push.
