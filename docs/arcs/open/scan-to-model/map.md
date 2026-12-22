# Map: scan to model

The structural model only: the kinds of thing, the stages, and who owns what. Rules and settings belong in each stage's design document.

## Shape

```
scan ──> ingest ──> working cloud ──> meshing ──> mesh ──> texturing ──> textured mesh ──> export ──> model
           └──────> colour cloud ──────────────────────────────^
```

One command runs the four stages in this order: `lidar-to-3d <scan.ply> -o <model.glb|model.obj>`. The stages are not commands of their own.

## Kinds of thing

Terms already defined in `openspec/config.yaml` (scan, point cloud, mesh, bake, model) keep that meaning. New ones:

| Kind | What it is | Owned by |
| --- | --- | --- |
| Working cloud | The scan thinned to the detail the mesh needs, cropped | ingest |
| Colour cloud | The scan thinned less, cropped, with colours: the source of the texture | ingest |
| Mesh | Triangles in scan coordinates, simplified to the target count. No colours, no UVs | meshing |
| Position map | For every texture pixel, the point on the mesh it covers | texturing, never leaves it |
| Textured mesh | The mesh with UVs, and its colour image | texturing |
| Model | The files the user gets | export |

## Regions

| Region | Module | Reads | Writes |
| --- | --- | --- | --- |
| Spine | `cli.py`, `pipeline.py`, `blender.py` | the user's options | the run's working folder |
| Ingest | `ingest.py` | the scan | working cloud, colour cloud |
| Meshing | `meshing.py` | working cloud | mesh |
| Texturing | `texturing.py` and its Blender script | mesh, colour cloud | textured mesh |
| Export | `export.py` and its Blender script | textured mesh | model |

Modules live in `src/lidar_to_3d/`. A stage imports the shapes it reads and never another stage's functions; only `pipeline.py` calls the stages.

## Decisions

1. **The colour comes from the scan, not from the mesh.** Blender cannot bake from a point cloud, and a mesh at 2 cm has already lost the detail of a scan at 2 mm. So Blender unwraps the mesh and bakes the position map, and Python colours each pixel from the colour cloud near that position. Meshing therefore never handles colour. The alternative, baking a dense coloured mesh onto the simplified one, keeps everything in Blender but caps the texture at the mesh's detail.
2. **Ingest is the only stage that reads the scan, and it reads it in pieces.** No stage holds the full scan in memory. Ingest makes both clouds in one pass and does the cropping, so no later stage knows about cropping.
3. **Stages hand over files in a working folder.** Blender is a separate process and needs files anyway. It also lets each stage be tested alone and its result be looked at. The folder is temporary unless the user asks to keep it.
4. **One way to run Blender.** `blender.py` in the spine builds the command with the flags `openspec/config.yaml` requires and turns a failed script into an error. Texturing and export both use it.
5. **Coordinates stay the scan's own until export.** Metres, Z up. Export alone converts to what a format expects, such as Y up in glTF. If a scan's coordinates are too large for single precision, ingest shifts them and the shift is part of both clouds.
6. **Unseen stays unseen.** Meshing removes surface that no scan point supports. No later stage adds geometry.
7. **The GPU is an accelerator, not a requirement of the command.** Baking uses CUDA when it is there and the CPU otherwise.

## Order

The skeleton first, as one change. Then ingest, meshing, texturing and export, each checked on the sample scan. Export can be built any time after the skeleton, since a small hand-made textured mesh is enough to test it.

## Out of scope

Aligning several scans, scans that are not PLY, removing vegetation, filling holes, and splitting a model into tiles or levels of detail.

## Amendments

None.
