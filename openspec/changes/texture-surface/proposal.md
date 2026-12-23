# Proposal

Tracking issue: #14

## Why

The command turns a scan into a mesh and then stops, because nothing puts the scan's colours on it yet. The rules for that stage were settled with the user on 2026-12-23 in `docs/arcs/open/scan-to-model/design-texturing.md`, after a trial and a comparison of unwrapping methods.

## What Changes

Region: texturing in `docs/arcs/open/scan-to-model/map.md`, plus what its amendments 3 and 4 require in the spine.

- **Texturing is built.** From the mesh and the colour cloud it makes the textured mesh: an OBJ with UVs, its MTL and `colour.png`. Every pixel gets the colour of the nearest scanned point, also on closed gaps, and the colour reaches past the edge of every patch.
- **xatlas unwraps the mesh**, in blocks, in a process of its own with a time limit. When it hangs or fails, Blender unwraps instead and the run says that the texture is less sharp.
- **Open3D finds the place of every pixel** by casting rays at the triangles laid flat, as the user decided on 2026-12-23. It works in bands of rows, each coloured at once, so the position map never exists as a whole. No GPU is needed.
- **New option `--texture-size PIXELS`**, 512 to 16384, by default 8192, checked before any work starts.
- **Blender cannot outlive the command any more.** Today it runs on when the command is killed. A call can also have a time limit, because Blender's own unwrapping can hang too. Blender is used here only when xatlas fails.
- **New dependency `xatlas`** (MIT). It has a wheel for Python 3.13 on Linux and needs no library beyond those the development shells have, the one for CI included.

- **A point that is exactly black has no colour.** Decided by the user on 2026-12-23. In a real street scan 4.7 % of the points are 0, 0, 0 because no camera saw them. Ingest leaves them out of the colours, so their places take the colour of the nearest point that has one. They still count for the shape.
- **The project's licence, AGPL-3.0,** is named in `pyproject.toml`.

After this change a scan with colours runs through texturing and stops at export, as a scan without colours does today. With `--keep-work` the textured mesh stays and can be opened in a viewer.

Planning it on the church and on generated shapes showed cases that `design-texturing.md` does not foresee. The design lists them under "Entries for the rules", and a task adds them there. The main ones:

- xatlas ignores triangles below a fixed size. The mesh of a generated scan of a few millimetres got no UVs at all. The mesh is therefore scaled before unwrapping.
- On a generated scan of a street, 1000 by 10 m, patches ran along the whole length and 2.5 % of the image was used. With a limit on the size of a patch it is more than half.
- Blender's unwrapping never ends when a triangle has two corners in the same place. Such triangles are kept out of it.

Not part of this change: the JPEG in the finished model, which is export's work.

## Capabilities

### New Capabilities

- `pipeline-texturing`: how the mesh gets its colours, how sharp and complete the image is, what happens when unwrapping fails, what the user learns on the way, and what stops the stage.

### Modified Capabilities

- `pipeline-command`: the option `--texture-size`, and the first stage that is not built is now export.
- `pipeline-stage-files`: what the textured mesh holds is stated more exactly, and a damaged mesh is refused like a damaged cloud.
- `pipeline-ingest`: points that are exactly black have no colour.
- `pipeline-blender`: Blender ends with the command, can have a time limit, and running out of memory is explained.

## Impact

- Code in `src/lidar_to_3d/`: `texturing.py` gains the stage. New are `unwrapping.py`, `places.py`, `colouring.py` and one script for Blender. `workers.py` gets a time limit, `blender.py` the three points above, `meshing.py` a way to read the mesh. `cli.py` and `pipeline.py` carry the option.
- Tests: all but those of the fallback, and two that let Blender check the result, run in CI. `tests/check_sample_scan.py` covers texturing on the church and is run by hand.
- `pyproject.toml` and `uv.lock` get `xatlas`.
- On the church the trial took 72 s and 3.9 GB of memory, and 143 s and 6.3 GB at 16384 px.
- The project's support for CUDA stays as it is. Nothing in the product uses it at the moment.
- Docs: `arc.md` ticks texturing, `design-texturing.md` gets its entries, and the terms in `openspec/config.yaml` follow.
