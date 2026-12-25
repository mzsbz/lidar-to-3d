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
- It sees nothing of the scan. Sizes are written as numbers, measured in views and sections before.
- It gives the same church every time. Whatever is random needs a seed that is written down: `random.Random(7)`, `numpy.random.default_rng(7)`, and the seed of every Blender modifier and node. Never use the time, or the order of a set.
- It loads no files, neither pictures nor models. Materials are made of Blender's own nodes.

`uv run python -m rebuild build --twice` finds a missing seed and names the part that differs.
