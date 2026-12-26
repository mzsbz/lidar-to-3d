# Rebuilding a church from its scan

This folder is for developers of the project. It is no part of the program `lidar-to-3d` and is not in its wheel. It turns a laser scan into a clean church that is modelled again in Blender scripts, and compares the result with the scan. Why it works this way is in `docs/arcs/open/agent-rebuild/`.

## Commands

Run them from the top folder of the project, inside `nix develop`. The scan and today's model are large files that are not in Git: `boa_morte.ply`, and the `church.glb` that `lidar-to-3d` makes from it.

| Command | What it does |
| --- | --- |
| `uv run python -m rebuild frame --scan SCAN --model MODEL` | measures how the church stands in the scan and compares it with the record; `--write` records it |
| `uv run python -m rebuild blueprint --scan SCAN --model MODEL` | sorts the scan's points by place, and draws the views and sections of `building.toml` |
| `uv run python -m rebuild view --side front --box X Y Z X Y Z` | one more straight-on picture of the scan, for example a close one |
| `uv run python -m rebuild section --axis z --at 1.5 --box X Y Z X Y Z` | a cut through the scan, and through the church if it is built |
| `uv run python -m rebuild trace --side right --box X Y Z X Y Z` | proposes outlines of repairs on a wall from the scan's colours |
| `uv run python -m rebuild outlines FILE` | draws recorded or proposed outlines beside the scan |
| `uv run python -m rebuild build` | builds the church in Blender; `--twice` proves that it comes out the same |
| `uv run python -m rebuild check` | compares the church with the parts list and the scan, and draws both from the fixed cameras; ends with 1 while a failure has no reason |
| `uv run python -m rebuild page` | writes the page on which the user answers the questions, looks at each region and compares scan and church, one step at a time; `--since FILE` begins with what changed since the list that they answered |

`--help` after a command lists its options. `--building FOLDER` takes another building than the church, such as the small house of the tests, and `--out FOLDER` another output folder.

## Where the files go

Everything is written to `out/church/`, which Git ignores.

| Path in `out/church/` | What it is |
| --- | --- |
| `blueprint/` | the scan sorted by place, and its views and sections. It is made for one frame, and refused for another |
| `church.blend` | the church, to open in Blender |
| `church.npz`, `church.json` | its triangles and parts, for the checks |
| `checks.json`, `pictures/` | what `check` found, and scan and church from the same cameras |
| `outlines/` | proposed outlines, and pictures of outlines beside the scan |
| `page/index.html` | the review page, which opens from disk. It keeps the answers in the browser, or in the artifact's database when it is shown as a private artifact on claude.ai, and uploads nothing by itself. `Copy my answers` gives them as text |

## Showing the user a corrected list

After a correction the user should see only what is different. Give the page the parts list that they answered:

```sh
git show <commit>:rebuild/church/parts.toml > out/parts-before.toml
uv run python -m rebuild page --since out/parts-before.toml
```

The page then begins with `Changes`, one card for each entry that is new, gone or different, and ends that step with one approval of the whole list. Old answers to what did not change stay valid. Those to what changed are shown and no longer count. In the collection `answers` a new answer to something that changed has an id with its version, such as `entry-12-de62bd34`, and the old one stays in `entry-12`. The approval is the document `approval`, with the version of the list in `list`. If there was already one for another version, it is `approval-<version>`.

## The church

`church/` holds the building. All numbers are metres in its own frame: x to the right as you face the front, y towards the back, z up, and the origin on the ground in the middle of the front.

| File | What it holds |
| --- | --- |
| `building.toml` | the frame, the credit, and the views, sections and cameras. A view with a `region` is a close one and carries the numbers on the page; one without shows the whole church |
| `parts.toml` | the parts list: every thing of the church with its number and places. Numbers are never used again; a removed one goes to `retired`. An entry can have a `question` for the user, which ends with a recommendation and is deleted once it is answered. `question_side` and `question_box` choose its picture when the automatic one is poor |
| `volumes.py` | the zone of each region, the shared measures, and the rough shapes that stand in for a region until it is built |
| `regions/<region>.py` | the modelling script of one region |
| `outlines/<wall>.toml` | the marks on one wall, such as repairs and cracks, as measured outlines |
| `reasons.toml` | why a failed check may stay as it is |

## What a region script may do

A region is one file with one function, which gets the `Site` that it builds on:

```python
from rebuild.for_blender.site import Site, mesh_object
from rebuild.volumes import box


def build(site: Site) -> None:
    half = site.volumes.HALF
    wall = mesh_object(box("wall", (-half, 0, 0, half, 0.4, 6)))
    site.add(wall, "Front wall", entry=6, seen="seen")
```

- It imports shared measures from `site.volumes` and never from another region. `build` refuses that.
- Everything that it makes goes through `site.add`. Each thing gets its `entry`, the number on the parts list, and every one of its places gets its own thing. Details are added with `parent` and need no number.
- `seen` says how clearly the scan shows a thing: `seen`, `partly seen` or `invented`. Whatever is below it inherits the mark, and a detail can have its own.
- A region that hands nothing over shows its rough shapes. It is measured and not judged. The first real part needs a parts list that the user has reviewed.
- It sees nothing of the scan. Sizes are numbers that were measured before: in the script, in the volumes, or as outlines. A program may propose an outline; whoever models has looked at it beside the scan before it is recorded.
- It gives the same church every time. Whatever is random needs a seed that is written down: `random.Random(7)`, `numpy.random.default_rng(7)`, and the seed of every Blender modifier and node. Never use the time, or the order of a set.
- It opens no file itself, neither pictures nor models. The build has read and checked the outlines of the walls and gives them as `site.outlines("nave-right")`. They are in `church/outlines/`, in Git.
- It uses no image, not even one that it draws itself. Materials are made of Blender's own nodes.

`uv run python -m rebuild build --twice` finds a missing seed and names the part that differs. It compares the parts, every triangle, the values stored on the meshes and the materials.

## Marks on the walls

Repairs, faded areas, stains, writing and cracks are copied where the scan shows them, as measured outlines. A wall has one file, such as `church/outlines/nave-right.toml`:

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

1. `uv run python -m rebuild trace --side right --box X Y Z X Y Z` proposes grey repairs on a coloured wall. It writes a file and a picture to `out/church/outlines/` and never into `church/`. It compares hues, so what is only darker or lighter is left alone. It knows no shadows, stains, faded areas or cracks, and finds nothing useful on a white wall.
2. Copy what is right into the file of the wall, correct its points, add what was missed, leave out shadows, and give each its `entry`.
3. `uv run python -m rebuild outlines FILE` draws a file with its numbers, beside the scan. `--box` gives a closer look.

A region puts them on the mesh of its wall:

```python
from rebuild.for_blender import marks

for piece in marks.put([wall, foot], site.outlines("nave-right")):
    site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen)
```

`put` gets everything that an outline can run over, with its materials and without modifiers. The mesh then carries the values that `for_blender/marks.py` describes, and a material reads them with the node *Attribute*: `repair` is 0.10 on the edge, more inside and 0 far away. So that a border shows no seam, the material has to take its patterns from the place in the world.
