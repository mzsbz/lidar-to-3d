# Rebuilding a church from its scan

This folder is for developers of the project. It is no part of the program `lidar-to-3d` and is not in its wheel. It turns a laser scan into a clean church that is modelled again in Blender scripts, and compares the result with the scan. Why it works this way is in `docs/arcs/closed/2026-12-29-agent-rebuild/`.

## Commands

Run them from the top folder of the project, inside `nix develop`. The scan and today's model are large files that are not in Git: `boa_morte.ply`, and the `church.glb` that `lidar-to-3d` makes from it.

| Command | What it does |
| --- | --- |
| `uv run python -m rebuild frame --scan SCAN --model MODEL` | measures how the church stands in the scan and compares it with the record; `--write` records it |
| `uv run python -m rebuild blueprint --scan SCAN --model MODEL` | sorts the scan's points by place, and draws the views and sections of `building.toml` |
| `uv run python -m rebuild view --side front --box X Y Z X Y Z` | one more straight-on picture of the scan, for example a close one. `--points` draws the scan's own points instead of its mesh |
| `uv run python -m rebuild section --axis z --at 1.5 --box X Y Z X Y Z` | a cut through the scan, and through the church if it is built |
| `uv run python -m rebuild trace --side right --box X Y Z X Y Z` | proposes outlines of repairs on a wall from the scan's colours |
| `uv run python -m rebuild outlines FILE` | draws recorded or proposed outlines beside the scan |
| `uv run python -m rebuild heights --edge X Y X Y ...` | measures the ground as a table of heights, and says how much of it inside the edge the scan shows |
| `uv run python -m rebuild build` | builds the church in Blender, and prints the seconds of each region; `--twice` proves that it comes out the same |
| `uv run python -m rebuild film` | draws the church from the film cameras, in the late afternoon and the overcast light; `--only NAME ...` and `--light overcast` draw some of the pictures. `--kelvin 3700 5000` tries other warmths of the afternoon, `--scan` draws the scan from the same cameras, and `--large` draws them twice as wide and high |
| `uv run python -m rebuild samples` | builds the samples of the kit without any region, and draws them on one sheet; `--only NAME ...` draws some of them again, `--twice` proves that they come out the same |
| `uv run python -m rebuild check` | compares the church with the parts list and the scan, and draws both from the fixed cameras; ends with 1 while a failure has no reason. `--region front` checks one region alone, in a fraction of the time |
| `uv run python -m rebuild page` | writes the page on which the user answers the questions, looks at each region and compares scan and church, one step at a time; `--since FILE` begins with what changed since the list that they answered |

`--help` after a command lists its options. `--building FOLDER` takes another building than the church, such as the small house of the tests, and `--out FOLDER` another output folder.

## Looking at the scan's own points

The scan's mesh rounds off or drops whatever is thinner than a few centimetres: wires, clamps, rods and hooks. `view --points` shows the points themselves, each as a square of 6 mm in its own colour and at least one pixel wide, and of several behind each other the nearest. It needs neither Blender nor a graphics card. This is a clamp of the lightning conductor on the left tower, seen from behind:

```sh
uv run python -m rebuild view --points --side back --box -11.8 2 12.4 -10.2 5 14 --scale 600
```

**Magenta is a place without a point.** No wall of the church has that colour, while a white gap would look like a white wire. Inside a wall a gap mostly means that something in front of it kept the laser away. So it is a shadow and not the thing itself:

- It lies beside the thing, on the side away from the scanner, and it is as wide as the thing or wider.
- The scanner stood in several places, so one iron can throw several gaps that run together where it touches the wall. A clamp shows as an upright strip with slanting branches.
- To find where the thing is, look at the same place from another side, and with `section` for points that hang in the air in front of the wall.
- Even specks all over a wall are only the distance between its points. They go away at a smaller `--scale`.
- Large magenta areas are faces that the scanner could not see, such as the top of a cornice, or panes that the laser went through.

The box cuts off what lies in front of it, so a box that begins behind a wall shows the room. A box that holds only the air in front of a wall shows the irons alone. `--grey` and `--of rebuild` are refused with `--points`.

## Where the files go

Everything is written to `out/church/`, which Git ignores.

| Path in `out/church/` | What it is |
| --- | --- |
| `blueprint/` | the scan sorted by place, and its views and sections. It is made for one frame, and refused for another |
| `church.blend` | the church, to open in Blender |
| `church.npz`, `church.json` | its triangles and parts, for the checks |
| `checks.json`, `pictures/` | what `check` found, and scan and church from the same cameras |
| `checks-front.json` | what `check --region front` found. `checks.json` stays as it was |
| `outlines/` | proposed outlines, and pictures of outlines beside the scan |
| `film/` | the film pictures, such as `main-afternoon.png`, `main-afternoon-3700K.png` with another warmth, `main-scan.png` of the scan, and `main-afternoon-large.png` twice as wide and high |
| `samples/` | `sheet.png` with all samples for a phone, each picture alone, and `samples.blend` |
| `page/index.html` | the review page, which opens from disk. It keeps the answers in the browser, or in the artifact's database when it is shown as a private artifact on claude.ai, and uploads nothing by itself. `Copy my answers` gives them as text |

## Showing the user a corrected list

After a correction the user should see only what is different. Give the page the parts list that they answered:

```sh
git show <commit>:rebuild/church/parts.toml > out/parts-before.toml
uv run python -m rebuild page --since out/parts-before.toml
```

The page then begins with `Changes`, one card for each entry that is new, gone or different, and ends that step with one approval of the whole list. Old answers to what did not change stay valid. Those to what changed are shown and no longer count. In the collection `answers` a new answer to something that changed has an id with its version, such as `entry-12-de62bd34`, and the old one stays in `entry-12`. The approval is the document `approval`, with the version of the list in `list`. If there was already one for another version, it is `approval-<version>`.

## What the check measures

| What | When it fails |
| --- | --- |
| each region | the median distance from its points to the nearest surface is more than 1 cm, or fewer than 85 % of them lie within 2 cm |
| each built thing | the median distance is more than 1 cm, over the points to which this thing is the nearest surface. One with fewer than 100 such points and an *invented* one are listed and not judged. The share within 2 cm is shown and not judged |
| each thin surface | more than half of its squares with 20 to 99 points are more than 3 cm off, from five squares on |
| each entry | a thing is missing, too many or in another place than the list says |
| each closed room | at least 5 of 2 million rays from within it leave the building past all parts |

A region has millions of points, so a small thing in the wrong place shows only in its own distance. What has hardly any points, such as a lightning conductor, is found only by the parts list. `checks.json` has the points, the median and the share of every thing, under `things`.

**A mean surface stands in for relief that the scan does not show.** The waves of the roof tiles are 4.7 cm high and invented, so against the waves themselves a right roof fails and can hardly be told from a wrong one. A part with such relief states the surface around which it goes up and down, and its distance and its thin surfaces are measured there. The church, its pictures and the page keep the waves. `tiled_roof` states it by itself. Another part does it in its script, before it is handed over:

```python
from rebuild.for_blender import mean

mean.state(thing, sheet)  # a Shape that faces outwards, in the coordinates of the object
```

The sheet covers the whole part. The build stops when any place of the part lies more than 6 cm from it.

**No light may fall into a closed room.** A roof whose edge does not reach the wall shows as a bright line in a dark window, and the scan has few points there. `building.toml` records rooms, and the check sends rays from random places in each, level or upwards. Panes and leaves count as closed. The report names up to three holes by their place:

```toml
[[room]]
name = "nave"
region = "nave"               # judged once this region is built, until then only measured
box = [-9.5, 6.0, 2.0, 9.5, 31.0, 10.7]  # free of walls, and as high as the eaves allow
```

A small gap below the roof is hard to see from a large room: 5 cm along 1 m let out 26 rays past a wall 10 cm thick, 10 past 30 cm and 2 past 80 cm. So a pass says that nothing large is open, and the joint of wall and roof is looked at in a section too.

A failure is fixed, or `church/reasons.toml` says why it may stay. A hole in a room has no such reason. A reason for a distance names either a `region` or an `entry`, and then holds for all things of that entry:

```toml
[[reason]]
check = "distance"            # or "parts list" with an entry, or "thin surface" with an entry and facing
entry = 13
why = "The door stood open when it was scanned, and it is built closed."
```

**A reason for a distance can end.** `reaches` is the largest median that it excuses, in metres. Above that the failure is open, and the report and the page say so. Use it where a surface is uneven by nature and could still be built in the wrong place:

```toml
[[reason]]
check = "distance"
entry = 181
reaches = 0.025               # more than 0.01, because up to there nothing fails
why = "The points lie on blades of grass and between them."
```

## The church

`church/` holds the building. All numbers are metres in its own frame: x to the right as you face the front, y towards the back, z up, and the origin on the ground in the middle of the front.

| File | What it holds |
| --- | --- |
| `building.toml` | the frame, the credit, the views, sections and cameras for comparing with the scan, the film cameras as `[[film]]`, of which the last three show the left side and the back, the closed rooms as `[[room]]`, and the `[floor]` of the film pictures. A view with a `region` is a close one and carries the numbers on the page; one without shows the whole church |
| `parts.toml` | the parts list: every thing of the church with its number and places. Numbers are never used again; a removed one goes to `retired`. An entry can have a `question` for the user, which ends with a recommendation and is deleted once it is answered. `question_side` and `question_box` choose its picture when the automatic one is poor |
| `volumes.py` | the zone of each region, the shared measures, and the rough shapes that stand in for a region until it is built |
| `regions/<region>.py` | the modelling script of one region |
| `<region>/` | more files of a region whose script is too long for one, such as `front/wall.py`. Optional |
| `outlines/<wall>.toml` | the marks on one wall, or on the ground, such as repairs and cracks, as measured outlines |
| `heights/<name>.toml` | a table of heights of the ground, from the command `heights` |
| `kit/` | the materials and repeated parts that regions share, and their samples |
| `reasons.toml` | why a failed check may stay as it is |

## What a region script may do

A region has one file with one function, which gets the `Site` that it builds on:

```python
from rebuild.for_blender.site import Site, mesh_object
from rebuild.volumes import box


def build(site: Site) -> None:
    half = site.volumes.HALF
    wall = mesh_object(box("wall", (-half, 0, 0, half, 0.4, 6)))
    site.add(wall, "Front wall", entry=6, seen="seen")
```

- It imports shared measures from `site.volumes` and never from another region. The tests refuse that.
- A long one is divided into files in a folder with the region's name, and `regions/front.py` calls them: `from rebuild.church.front import wall`. The same rules hold for them, and only this region may import them, not even the kit.
- Everything that it makes goes through `site.add`. Each thing gets its `entry`, the number on the parts list, and every one of its places gets its own thing. Details are added with `parent` and need no number.
- `seen` says how clearly the scan shows a thing: `seen`, `partly seen` or `invented`. Whatever is below it inherits the mark, and a detail can have its own.
- A region that hands nothing over shows its rough shapes. It is measured and not judged. The first real part needs a parts list that the user has reviewed.
- It sees nothing of the scan. Sizes are numbers that were measured before: in the script, in the volumes, or as outlines. A program may propose an outline; whoever models has looked at it beside the scan before it is recorded.
- It gives the same church every time. Whatever is random needs a seed that is written down: `random.Random(7)`, `numpy.random.default_rng(7)`, and the seed of every Blender modifier and node. Never use the time, or the order of a set.
- It opens no file itself, neither pictures nor models. The build has read and checked the outlines of the walls and gives them as `site.outlines("nave-right")`. They are in `church/outlines/`, in Git. In the same way `site.heights("ground")` gives the table `church/heights/ground.toml`.
- It uses no image, not even one that it draws itself. Materials are made of Blender's own nodes.

`uv run python -m rebuild build --twice` finds a missing seed and names the part that differs. It compares the parts, every triangle, the values stored on the meshes and the materials. Blender's own operators are not all alike each time: `primitive_uv_sphere_add` begins its faces at another corner in every run, and `primitive_ico_sphere_add` does not.

`rebuild/shapes.py` makes bodies along a path: `swept` runs a profile along it, with a mitre at each corner, and `tube` makes a rail or a pipe. `lofted` makes one from outlines that lie one after the other, such as a bell. `mesh_object` turns all of them into objects:

```python
from rebuild.shapes import swept, tube

# Outwards and up. Against the clock from above, outwards is away from the building.
profile = [(0, 0), (0.1, 0), (0.2, 0.1), (0, 0.1)]
cornice = swept("cornice", profile, [(-3, 0, 6), (3, 0, 6), (3, 8, 6)])
rail = tube("rail", [(0, 0, 1), (0, -0.4, 1), (1, -0.4, 1)], 0.015)
```

## The heights of the ground

`heights` measures the ground every half metre, writes a table in millimetres and says how well it fits the scan's points:

```sh
uv run python -m rebuild heights --without 172 174 175 176 --to rebuild/church/heights/ground.toml
```

- The points of left-out things never count. `--without` names entries that are built as bodies of their own, such as a raised path.
- `--edge` takes the corners at which the ground ends, by default `EDGE` of `volumes.py`. A corner outside of the scanned ground is named with its distance from it, and the command ends with 1. `--box` measures another place.
- A dot in the table is a place with too few points. `table.filled()` closes such holes smoothly from beside, and `table.at(places)` gives the height at any x and y, or NaN beside a hole.

The build reads all tables before the first region, and a damaged one stops it.

## Marks on the walls

Repairs, faded areas, stains, writing and cracks are copied where the scan shows them, as measured outlines. A wall has one file, such as `church/outlines/nave-right.toml`. All its marks go on everything that it is laid on, so the frames and the doors in the wall have files of their own:

```toml
side = "right"                # seen from here. Points are y, z for left and right, x, z for front and
                              # back, and x, y for top, in metres
[[outline]]
number = 1                    # within this file
kind = "repair"               # or "faded", "stain", "writing", "crack"
entry = 212                   # its number on the parts list
place = 3                     # which place of the entry, from 1. Optional
seen = "seen"                 # or "partly seen", "invented"
tone = 0.4                    # 0 dark to 1 light. Optional, else it follows from the number
edge = 0.2                    # 0 sharp to 1 soft. Optional, else 0.5
# runs = "across"             # only for a stain that was smeared sideways. Else it runs "down"
points = [[20.11, 6.42], [20.31, 6.40], [20.35, 6.18]]
holes = []                    # optional, each a list of points

[[outline]]
number = 2
kind = "crack"                # a line with a width. Writing may be one as well
entry = 212
seen = "seen"
line = [[21.4, 3.1], [21.5, 3.6]]
width = 0.003
```

Outlines with the same `entry` and `place` become one part, and need the same `seen`. There is no key for a colour, and nothing below 3 cm: both belong to the material.

**A mark that the parts list does not name** gets no entry of its own. It is recorded with the `entry` of the wall that it lies on, and handed over below that wall with `parent`. It keeps its own `seen`, and `check` counts it to the wall and not as a second thing.

1. `uv run python -m rebuild trace --side right --box X Y Z X Y Z` proposes grey repairs on a coloured wall. It writes a file and a picture to `out/church/outlines/` and never into `church/`. It compares hues, so what is only darker or lighter is left alone. It knows no shadows, stains, faded areas or cracks, and finds nothing useful on a white wall.
2. Copy what is right into the file of the wall, correct its points, add what was missed, leave out shadows, and give each its `entry`.
3. `uv run python -m rebuild outlines FILE` draws a file with its numbers, beside the scan. `--box` gives a closer look.

A region puts them on the mesh of its wall:

```python
from rebuild.for_blender import marks

for piece in marks.put([wall, foot], site.outlines("nave-right")):
    is_own = piece.entry == 212  # else it has the number of the wall and belongs to it
    parent = None if is_own else wall
    site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen, parent=parent)
```

`put` gets everything that an outline can run over, with its materials and without modifiers. The mesh then carries the values that `for_blender/marks.py` describes, and a material reads them with the node *Attribute*: `repair` is 0.10 on the edge, more inside and 0 far away. So that a border shows no seam, the material has to take its patterns from the place in the world.

The faces of the wall may have any shape. `put` cuts them finely near the outlines, and it hardly matters whether the wall was one face, long strips or squares before. Outlines narrower than 2 cm need `cell` 0.01.

## The kit

`church/kit/` makes what more than one region needs, so that it is judged once and looks the same everywhere. It runs in Blender, and it reads no region.

```python
from rebuild.church import kit

wall.data.materials.append(kit.material(kit.Material.RED_PLASTER))
```

A material is made once for each file, however many regions ask for it. A new one takes three steps, in one commit:

1. Its name goes into `Material` in `kit/__init__.py`, and into `tests/test_vocabularies.py`.
2. The function that makes it goes into `MAKERS` in `kit/materials.py`. `for_blender/nodes.py` is a short notation for its nodes.
3. A sample that shows it goes into `SAMPLES` in `kit/samples.py`:

```python
def red_wall(stage):
    from rebuild.for_blender.site import mesh_object

    wall = mesh_object(box("wall", (10, 18.7, 2, 10.8, 23.8, 6.6)))
    wall.data.materials.append(kit.material(kit.Material.RED_PLASTER))
    stage.add(wall, "Red wall")


SAMPLES = [
    Sample(
        "red-wall",
        "Red wall",
        Camera("red-wall", (16, 17, 3), (10.8, 21, 4.3), 35, (1200, 900)),
        red_wall,
    ),
]
```

`kit/plaster.py` makes painted plaster. The church has five: `RED_PLASTER`, `WHITE_PLASTER`, `BLUE_PLASTER`, `LIGHT_BLUE_PLASTER`, which is only on the feet of the bell chambers and of the curved gable, and `CREAM_PLASTER`, which is on the two spires and in the bell chambers. Each comes from a `Paint`, which names its colours and says how worn it is, and another one is another `Paint`. The nave has its own in `kit/worn_plaster.py`. `flaked()` is the red of the long walls: it scales off in long ledges, `orange`, `ochre` and `wash` say where another coat lies on it or paint ran over its repairs, and those have soft rims. `worn_white()` is the white of the frames: a repair is a flake with a torn border, thin cement is rust, and `chip` says where small flakes came off. `rained()` is the red of the back wall, on which a stain below tone 0.7 is black growth that ran down, and one of tone 0 a band of tar. `sooty(paint)` is a white from which dirt was never washed: how much lies on it comes from `kit/dirt.py`, and `RED_LEFT` says where a red coat was. The first lines of the file say what `tone` and `edge` of an outline mean on it. Writing has to be an area there, because as a line it gets the material of the cracks. Lines that were scored into a wall to look like blocks of stone belong to the wall and are no outlines. They are laid just in front of the finished wall, which keeps its shape:

```python
lines = [plaster.Scored(((18.7, 2.14, 0.9), (23.8, 2.17, 0.4)))]  # y, z, how clear it is there
stage.add(plaster.score([wall], Side.RIGHT, lines, "Lines of the wall"), "Lines of the wall")
```

Score the wall before `marks.put` cuts it, and let the lines run over the repairs as well. On another wall than the red one `score` and `crack` need its paint, such as `plaster.score([wall], Side.FRONT, lines, "Lines of the front", plaster.WHITE)`. `wide` makes them wider than those of the long walls.

Paint mostly fades from one tone into the next without a border. An outline would give it one, so such tones are spots that run into each other, and an outline is only for a border that the scan shows:

```python
spots = [
    plaster.Tint(20.3, 6.14, wide=0.22, high=0.11, hue=0.85, light=-0.4),  # dark mauve
    plaster.Tint(21.35, 3.75, wide=0.08, high=0.4, dust=0.6),  # a washed-out film
]
plaster.tint([wall], Side.RIGHT, spots)
```

The tones are kept in the corners of the wall, so it has to be built of faces that are no longer than 0.2 m; `tint` refuses a coarser one. Lay them before `marks.put` too. A wall without them has the usual paint everywhere.

`kit/stone.py` makes cement, sandstone and roof tile, and `crack()` for the cracks in cement. The cement is even and calm by itself, apart from the soft tones that rain leaves everywhere: dirt, growth, films that water left, lime, and places where the skin came off are outlines, and the first lines of the file say what `tone` and `edge` mean on it. Sandstone shows stains only. Where one body holds several casts, such as steps, it stores the numbers `CAST`, `BELOW` and `DIRT` on its faces. Then no cloud runs on from one step to the next, and dabs of dirt hang below each edge.

`kit/ground.py` makes asphalt, earth, grass and the paving of the forecourt: small set stones in curved rows, grey ones and light ones. The paving needs a sheet from `kit/paving.py`. The material draws the stones of the plain by itself. The light stones of borders and flowers, and two rows of grey ones beside them, are laid one by one, so that rows follow each line and no stone is cut:

```python
from dataclasses import replace

from rebuild.church.kit import cracks, ground, paving

marks = site.outlines("ground")
light = [mark for mark in marks.outlines if mark.kind == "repair" and mark.entry in (167, 168, 169)]
laid = paving.lay("Paving", outline, height, [paving.inlay(mark) for mark in light], [church])
things = [laid.ground, *laid.inlays]
paving.tint(things, [paving.Tint(15.9, -5.2, 0.7, 1.3, joint=0.95)])
others = [
    mark for mark in marks.outlines if mark not in light and mark.entry not in (172, 175, 176)
]
cracks.put(things, replace(marks, outlines=tuple(others)), 0.05, ground.crack())
```

The entries 172, 175 and 176 are the raised paths and the ramp. They are of cement, and their marks go to them.

`height` gets many places from above and says how high the ground is there. `laid.inlays` are the light stones of each outline, in the same order. A border may reach the outline of the paving or of a hole, such as `church`: its stones then end a little behind the wall that stands there. `Tint` is a soft spot where joints are washed out or full of mortar, or where earth lies or stones are missing. What `tone` and `edge` of an outline mean on the paving is in the first lines of `kit/ground.py`. All flowers and borders of the church together have some 22,500 stones, 13,800 of them light, and take about ten seconds.

A wall with cracks takes its marks through `cracks.put` of `kit/cracks.py` instead of `marks.put`, with the `crack()` of its own material. A crack is no even line: it opens and closes, breaks off, and has soft dirt beside it. `cracks.put` lays a strip that is wider than the crack, and the material draws both from the width that the outline gives:

```python
cracks.put([platform], site.outlines("front-platform"), 0.01, stone.crack())
```

The list is read without Blender as well, so `bpy` and what needs it are imported inside the functions. `stage.add` takes a thing with everything below it, and `stage.outlines("nave-right")` gives the marks of a wall. Each sample is drawn alone. The sheet keeps the order of the list, so what matters most stands first, and a title should fit into one line of it. One that copies a place of the building stands at its true place and gets that place as its last value, a `View` as in `rebuild/views.py`. The sheet then shows it beside the scan, from the same side and at the same scale, which needs the blueprint. Samples follow the same rules as regions: no image, no other Blender file, and the same result every time. Marks for one sample alone are each a `Patch` of `kit/sample_marks.py`, and stand in the file of the sample. `outlines/` holds only those of the church.

### Uneven bodies

No wall of the church is flat. These files build bodies whose faces follow measured numbers. The numbers stay with the region, as in `front/faces.py`.

| File | What it has |
| --- | --- |
| `kit/faces.py` | `Face`, a wall that is not flat, from a table of places in millimetres, and `curve`, a line without a bend through the rows of a table. NumPy alone |
| `kit/bodies.py` | `slab`, an upright body with any outline, holes and round edges, whose face follows a `Face`; `floor`, the same lying down; `along`, a body along x whose section changes; `layer`, `fade` and `worn` for thin mortar, bleached paint and dust on top of another body; `plain`, which makes an object with few faces at its hidden back |
| `kit/traced.py` | `put`, which puts the outlines of a region's files on its things and hands each mark over with the right entry and parent |
| `kit/walls.py` | `wall`, the same as `slab` for any side of the church; `behind`, which ends such a body just before the face of the wall around the corner; `upright`, which makes an object of it with few faces at its hidden back; `coated`, which makes one of what runs along a wall, with another paint for each part of its outline; `bleached`, which takes the paint of such a thing away all over; `grown`, which stores how much dirt and black growth lies on a body from `kit/runs.py`. Cement and `worn_plaster.sooty` show it |
| `kit/dirt.py` | the dirt at the top of a wall, from the tables of a region: `shares` and `along` by the height below the lip of a moulding, `by_height` for piers and blocks, and `panels` for those of a low wall, up which the growth climbs from the ledge below them |
| `kit/runs.py` | `Run`, the measured section of a moulding or a low wall at some places along it, and `Edge`, how it goes on inside the wall; `bodies` makes one body of each edge, with a mitre where two meet; `turned` lets the end of a body turn into the wall; `pier` and `block` stand in and at the ends of a low wall, and `pier_behind` on its inner side. The top of an edge can be a `Run` as well, and `places(..., also=…)` takes in the places of its table. NumPy alone |
| `kit/gutters.py` | `gutter`, the mortar between the lowest tiles and the low wall in front of them, whose top follows a `Face` |
| `kit/shaping.py` | `Place`, where an opening stands in a side of the church. A frame or a leaf is drawn flat, with its measured places along the wall and up, and `stand` sets it on the leaning `Face`. `fine` gives an outline more corners, so that it can follow a warped face |
| `kit/cuts.py` | `cut_out`, which takes bodies away from a finished thing, such as a hole or a broken corner, and `dice`, which cuts what one can see of a thing into small faces, so that tones can change across it |

```python
from rebuild.church.kit.bodies import plain, slab
from rebuild.church.kit.faces import Face

# Millimetres along y, from the left to the right, the highest row first.
rows = [(12, 4, 0, -3, -9), (6, 1, 0, 2, -4), (0, 0, 3, 1, 0)]
# Its first x, its foot, and the steps from one place to the next along x and z.
WALL = Face(-3.0, 0.0, (1.5, 2.0), rows)
outline = [(-3, 0), (3, 0), (3, 4), (-3, 4)]  # x and z, against the clock
wall = plain(slab("Wall", outline, WALL.at, back=0.4, soft=0.004), kit.Material.WHITE_PLASTER)
```

A `Face` and a `slab` look to the front. For another side build one that looks to the front and turn it, as `_back` in `front/gable.py` does.

### Builders

`kit/builders.py` holds what regions build again and again. All sizes are metres, and each builder gives back its things with their materials, hung below one another. A region gives the topmost one to `hand_over` with its entry, and everything below it comes along.

| Builder | What it makes | The topmost thing |
| --- | --- | --- |
| `window` | a square or an arched window: a frame, leaves with bars and boards, and panes | `frame` |
| `round_window` | a round one with a raised ring, or without one in a round hole | `ring`, or `leaf` if it has no ring |
| `balcony` | a slab with rounded shoulders and a spout, and a railing with bulging bars | `slab` |
| `door` | a frame, a fan of glass, and two leaves of which one is the mirror of the other | `frame` |
| `leaf` | one leaf alone, for a door whose frame belongs to the region | the leaf |
| `moulding` | a profile along a path, with one mitre at each corner, whose edge can be crumbled at some places | the moulding |
| `low_wall` | a wall that follows a line of measured heights, with a moulding on top, piers and corner blocks | `wall`, and each of `piers` |
| `tiled_roof` | slopes of tiles of any outline, flat or following measured heights, and a ridge with mortar | each of `slopes`; the ridge hangs below the first |

This region is the right wall of the small house in the tests, with its five windows:

```python
from rebuild.church import kit
from rebuild.church.kit.builders import Bar, Frame, Spot, hand_over, window
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, relief
from rebuild.for_blender.site import Site
from rebuild.views import Side

FRAME = Frame(side=0.10, top=0.14, foot=0.08, proud=0.03)
CROSS = [Bar((0, 0), (0, 1.2), 0.06), Bar((-0.4, 0.8), (0.4, 0.8), 0.04, out=0.004)]


def build(site: Site) -> None:
    v = site.volumes
    places = [1.4, 2.8, 4.2, 5.6, 7.0]  # the middle of each window
    outline = [(v.FRONT_BACK, 0), (v.NAVE_BACK, 0), (v.NAVE_BACK, 3.9), (v.FRONT_BACK, 3.9)]
    layers = [Layer(outline, 0)]
    for y in places:
        # A hole is a little smaller than its frame, which covers its sides.
        left, right = y - 0.38, y + 0.38
        layers.append(Layer([(left, 1.42), (right, 1.42), (right, 2.58), (left, 2.58)], None))
    shape = relief("Wall", layers, 0.4)
    wall = made(shape, kit.Material.CEMENT, Spot(Side.RIGHT, (v.HALF, 0, 0)))
    site.add(wall, "Right wall", entry=7, seen="seen")
    for i, y in enumerate(places, 1):
        spot = Spot(Side.RIGHT, (v.HALF, y, 1.4))
        thing = window(spot, 0.8, 1.2, 0.3, FRAME, leaves_at=0.12, border=0.04, bars=CROSS)
        hand_over(site, thing.frame, f"Window {i}", entry=4, seen="seen")
```

- `hand_over` names what is below a thing, such as `Window 3, panes`. `details` marks what the scan shows less clearly: `details={"panes": "invented"}`.
- A `Spot` is a place in the church and the side from which it is seen. From there a builder counts x to the right, y into the wall and z up, so on the left side of the church x runs towards the front. A window, a door and a balcony begin at the middle of their foot, a round window at its middle, and a `leaf` ends at it, with its hinge on the left, or on the right with `is_right`. `moulding`, `low_wall` and `tiled_roof` take places in the church instead.
- `Bar`, `Disc`, `Plate`, `Strip` and `Panel` are painted on a frame or a leaf one after the other: a later one covers an earlier one, and all of it is one body. `out` is how far a piece stands out, and a negative one is a groove.
- The path of a moulding runs against the clock as seen from above, and its profile is given outwards and up, as for `swept`. The outline of a slope begins with the left and the right end of its eaves, as seen from outside.
- **A roof that sags** gets `heights`, one table for each slope or `None`. It is a `Face` that lies down: at places of x and y it says how high the tiles are, in millimetres, with the highest y in the first row. The outline stays flat and gives the border as seen from above; the tiles move straight up or down from there, so columns and courses stay straight. The table has to reach over the whole slope. The ridge takes a line with several points.
- **Where the tiles end** is even, unless the scan shows it: `courses=[Courses(0.33, [(0, 0.17), (25, 0.02)])]` has one entry for each slope or `None`. The courses are 33 cm apart up the slope, and the second one begins 17 cm above the eaves at their left end and 2 cm above them 25 m further on. With `least=0.2` a last course of less than 20 cm goes to the tiles below it.
- **Single tiles** can be lighter or darker: `singles=[Single(8.0, 25.7, 1.0)]` is the tile at that x and y, from -1, dark and dirty, to 1, light and clean. All others stay as they are. `panes=[(x, y, 0.0)]` lays a tile of glass over the one at that place; the third number says how far it stands out of the roof, in metres.
- **Dark tiles** lie on every slope, alone or two or three together: 3 of 100, unless `dark=[Face(...)]` says otherwise, with one table for each slope or `None`. It is a `Face` like the `heights` and gives how many of a thousand tiles are dark at places of x and y.
- **The line of a `low_wall`** is the upper edge of its face, straight from one measured place to the next, and runs like the path of a moulding. `top` is the section of the moulding, whose heights count down from that line. A `Pier` is placed by the distance of its middle from the start, and stands `proud` of the face. With `behind` it is a corner block, whose moulding goes all around.
- What cannot be built is refused, and the message names the size, for example of a frame that leaves nothing of its opening.
- The edge of a cornice crumbles where a region says so: `moulding(..., broken=[Broken(at=2.4, length=0.30, depth=0.03)])` breaks 3 cm off, over a length of 30 cm, around the place that is 2.4 m from the start of the path. With `high=0.02` only the lime on top is gone, down to 2 cm below the highest place, and with `seed` it breaks in another way. One sees the `core` there, which is cement. A place may not reach around a bend. The sample *crumbled-cornice* shows both kinds.
- What a builder makes is whole and clean apart from that, because every place of the church has its own wear. How worn a thing is as a whole follows from its material, which the caller chooses: `Frame(material=kit.Material.FLAKED_WOOD)`, `railing_material=kit.Material.RUSTY_METAL` for a balcony, `glass=kit.Material.DARK_GLASS` for a window.
- The panes of a round window can differ. `look` gets the middle of each pane, counted from the middle of the window, and says which glass it is and how light, from -1 to 1: `look=lambda place: (kit.Material.LIGHT_GLASS, 0.5) if place[0] > 0.1 else (kit.Material.CLEAR_GLASS, 0)`. `LIGHT_GLASS` is blind and pale, and `DARK_GLASS` also stands for a pane that is broken or open. The sample *tower-window-panes* shows all of them.
- What the scan shows at one place, such as peeled paint at the foot of one door, is an outline of its wall like any other. `kit/paint.py` says what the marks mean on wood:

  ```python
  made = door(spot, 1.70, 3.90, 0.30, frame, leaves_at=0.185, leaf=leaf, leaves_to=3.01)
  for piece in marks.put(made.leaves, site.outlines("nave-right-doors"), 0.01, paint.crack()):
      site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen)
  ```
- Frames, rings and slabs are of white plaster, unless a region gives them another `material`. The plaster is as clean as the builder's shapes: the lime along the lip of a cornice and the dirt below it are outlines too.
- `kit/builder_samples.py` calls each builder with sizes that were measured in the scan. Begin with one of these calls.

A new builder goes into `BUILDERS` in `kit/builders.py` and gets a sample. `tests/test_rebuild_kit.py` refuses one without a sample.

## The two lights

| Light | What it is for |
| --- | --- |
| `overcast` | judging colours. A white sky with a weak, wide sun, which tints nothing. Colours come out as they are, as in the pictures of the scan |
| `afternoon` | judging the look. A low, warm sun, a computed sky, and the colours of a film. The sun stands at the front right, unless the camera says otherwise |

The warmth of the afternoon is one number, `AFTERNOON_KELVIN` in `for_blender/pictures.py`, the temperature of its sun: the lower, the more orange. It is 4300, which the user chose among three. `film --kelvin 3700 5000 --only main` draws a picture for each of these and leaves the recorded number and the usual picture as they are. The sun stands in the same place in all of them.

A film camera can have a sun of its own, for a side that the usual one leaves in the shade:

```toml
[[film]]
name = "left-side"
position = [-26.0, 34.0, 2.8]
target = [-9.5, 13.0, 7.0]
lens = 24
size = [1920, 1080]
sun = [-1.0, -0.42]           # where it stands as seen from the church, as x and y. Optional
```

Only its side changes, and the sky turns with it. Its height, its warmth and its strength are the same for all. Without `sun` it stands at 1, -0.42. Of the church's nine cameras *left-side*, *air*, *back-left* and *back-right* have their own, so the nine pictures do not show one moment: each side is seen at an hour that lights it. A `[[camera]]` for comparing with the scan refuses the key.

`film --scan` draws the scan from the same cameras, in its own colours and on an empty background, so that a film picture can be laid beside it. It needs the blueprint and no church.

`film` draws `church.blend` from the `[[film]]` cameras of `building.toml`: `name`, `position`, `target`, `lens` in millimetres and `size` in pixels. `check` has cameras and lights of its own, and nothing here changes its pictures.

**`film --large`** draws every picture twice as wide and high, those of the church with 3840 by 2160 pixels, for a large screen or to look at from close up. It shows the same, goes together with the other options, and leaves the usual pictures as they are. On the project's machine all nine took 9 minutes with the graphics card. With the processor alone *main* took 13 minutes, so all nine should take about two hours. One alone comes with `--only main --light afternoon`.

### The floor

A building with a `[floor]` stands on a light neutral floor in its film pictures. The floor is not in `church.blend`, in the check or in any other picture.

```toml
[floor]
entry = 234                   # the side of the ground. The floor lies below its lower edge
colour = [205, 203, 200]      # what the camera sees, of 255
bounce = [124, 117, 113]      # as what it throws light back at the building
fade = [30.0, 110.0]          # metres from the middle of the ground, between which it fades away
```

- While the region of that entry is rough there is no floor. Once it is built, `film` stops if the entry has no part.
- The side may be one thing or several. Its upright faces have to share their corners all around, so that their lower edge is one closed line.
- The floor is one plane: of all that are nowhere above that lower edge, the one that is highest in the mean along it. So it leans a little as the ground does. It is lit as if it were level, because the low sun would show that it leans.
- The side of the ground reaches down to the plane in the same material. For the church it gets up to 93 cm longer at the back, where it looks 1.3 m high, and up to 28 cm in front. In `church.blend` it is 40 cm high everywhere; the rest belongs to the floor.
- Below the horizon the camera then sees the colour of the horizon, while the building is lit by the sky as it is.
