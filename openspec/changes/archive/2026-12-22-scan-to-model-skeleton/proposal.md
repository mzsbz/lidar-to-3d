# Proposal

Tracking issue: #5

## Why

The project can load a scan, but nothing connects that to a finished model. The map of the `scan-to-model` arc is ratified. Its first step is a skeleton: the command, the four stages and what each hands to the next, so that every later change fills in one stage without reshaping the others.

## What Changes

This change touches the spine and the boundary of every region in `docs/arcs/open/scan-to-model/map.md`. It holds no stage's rules.

- **The command.** `lidar-to-3d <scan.ply> -o <model.glb|model.obj>`, with two options: `--crop` for a box and `--keep-work` for the working folder.
- **Bad input is refused before any work starts**, with a message that says what to fix. A model that already exists is not overwritten.
- **The run.** `pipeline.py` calls ingest, meshing, texturing and export in order. The model appears under its final name only once it is complete, so a failed or interrupted run leaves none.
- **Unbuilt stages.** All four stages exist but do nothing yet. A run stops at the first one and names it, exits with an error and writes no model.
- **The shared shapes.** Working cloud, colour cloud, mesh, textured mesh and model each get a file format, a definition of what makes them valid, and one owner in code.
- **One way to run Blender.** `blender.py` builds the command. A failing script becomes an error that shows what Blender said. The existing Blender tests use it.
- **Removed:** `load_point_cloud`. It reads a whole file, which the map rules out for the scan. Its check for empty results moves into reading a cloud between stages.
- **Test material.** One small generated scene, available as every shape, so a stage can be tested without the stages before it.

## Capabilities

### New Capabilities

- `pipeline-command`: what the user can ask of the command, what it refuses, and what a run leaves behind when it succeeds, fails or is interrupted.
- `pipeline-stage-files`: the files the stages hand to each other, and what makes each valid.
- `pipeline-blender`: how Blender is run, and what a failure looks like.

### Modified Capabilities

None. `meta-shared-vocabulary` applies to the output formats and stage names as it stands.

## Impact

- Code: new `cli.py`, `pipeline.py`, `blender.py`, `meshing.py`, `texturing.py` and `export.py` in `src/lidar_to_3d/`. `ingest.py` is rewritten, and `__init__.py` gains the shared error types.
- `pyproject.toml`: the `lidar-to-3d` entry point. No new dependency.
- Tests: `test_ingest.py` is rewritten, `test_blender.py` and `test_gpu.py` run Blender through `blender.py`. Most new tests need neither Blender nor a GPU, so CI runs them.
- Docs: `docs/arcs/open/scan-to-model/arc.md` records the skeleton and becomes `filling`.
- The command cannot produce a model until all four stages are built.
