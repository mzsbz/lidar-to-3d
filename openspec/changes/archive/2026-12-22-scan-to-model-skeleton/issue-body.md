Tracking issue for change `scan-to-model-skeleton`.

## Summary

There is no command to run: the project can load a scan, but nothing connects that to a finished model. This change adds the command, the four stages and the files they hand to each other, so that every later change fills in one stage without reshaping the others. The stages themselves do nothing yet, and the command says so.

## Problem

- `src/lidar_to_3d/` holds only `ingest.py`, whose loader reads a whole file into memory. The map in `docs/arcs/open/scan-to-model/map.md` rules that out for the scan, which nearly fills the machine's memory.
- `pyproject.toml` defines no command.
- The two tests that start Blender each build the command line themselves. The map gives that to one module.

## Proposal

- `lidar-to-3d <scan.ply> -o <model.glb|model.obj>`, with `--crop` for a box and `--keep-work` to keep the intermediate files.
- Bad input is refused before any work starts, with a message that says what to fix.
- The model appears only once it is complete. A failed or interrupted run leaves none.
- A run stops at the first stage that is not built, names it and writes no model.
- Clouds and the mesh travel between stages as binary PLY, the textured mesh as OBJ with a PNG image. If ingest shifts large coordinates, both clouds record by how much.
- One module runs Blender and shows its output when a script fails.
- One small generated test scene exists in every file format, so each stage can be tested alone.

## Consequences

- The command cannot produce a model until ingest, meshing, texturing and export are built.
- An existing model is never overwritten. The user deletes it or picks another name.
- Intermediate files are written next to the output, so that folder needs room for them: about 1 GB for the sample scan.
- `load_point_cloud` is removed.
