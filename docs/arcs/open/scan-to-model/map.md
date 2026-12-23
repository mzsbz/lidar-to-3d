# Map: scan to model

The structural model only: the kinds of thing, the stages, and who owns what. Rules and settings belong in each stage's design document.

## Shape

```
scan ──> ingest ──> working cloud ──> meshing ──> mesh ──> texturing ──> textured mesh ──> export ──> model
           └──────> colour cloud ──────────────────────────────^

scan without colours:
scan ──> ingest ──> working cloud ──> meshing ──> mesh ──────────────────────────────────> export ──> model
```

One command runs the four stages in this order: `lidar-to-3d <scan.ply> -o <model.glb|model.fbx|model.obj>`. The stages are not commands of their own.

## Kinds of thing

Terms already defined in `openspec/config.yaml` (scan, point cloud, mesh, position map, model) keep that meaning. New ones:

| Kind | What it is | Owned by |
| --- | --- | --- |
| Working cloud | The scan thinned to the detail the mesh needs, cropped. Records the detail | ingest |
| Colour cloud | The scan thinned less, cropped, with colours: the source of the texture. Exists only when the scan has colours | ingest |
| Mesh | Triangles in scan coordinates, simplified to the target count. No colours, no UVs | meshing |
| Position map | For every texture pixel, the point on the mesh it covers | texturing, never leaves it |
| Textured mesh | The mesh with UVs, and its colour image | texturing |
| Model | The files the user gets: with the texture, or plain grey when the scan has no colours. When the model file does not carry the shift itself, one of them records the offset | export |

## Regions

| Region | Module | Reads | Writes |
| --- | --- | --- | --- |
| Spine | `cli.py`, `pipeline.py`, `blender.py`, `interrupts.py`, `workers.py`, `messages.py`, `nearest.py`, `obj.py`, `images.py` | the user's options | the run's working folder |
| Ingest | `ingest.py`, `ply.py` | the scan | working cloud, colour cloud if there are colours |
| Meshing | `meshing.py`, `facing.py` | working cloud | mesh |
| Texturing | `texturing.py`, `unwrapping.py`, `places.py`, `colouring.py`, and a Blender script for the fallback | mesh, colour cloud | textured mesh |
| Export | `export.py`, `glb.py`, `normals.py`, and a Blender script for FBX | textured mesh, or mesh; the shift | model |

Modules live in `src/lidar_to_3d/`. A stage imports the shapes it reads and never another stage's functions; only `pipeline.py` calls the stages.

## Decisions

1. **The colour comes from the scan, not from the mesh.** Blender cannot bake from a point cloud, and a mesh at 2 cm has already lost the detail of a scan at 2 mm. So the mesh is unwrapped with xatlas, Open3D finds the position map by casting rays at the unwrapped triangles, and Python colours each pixel from the colour cloud near that position. Meshing therefore never handles colour. The alternative, baking a dense coloured mesh onto the simplified one, keeps everything in Blender but caps the texture at the mesh's detail.
2. **Ingest is the only stage that reads the scan, and it reads it in pieces.** No stage holds the full scan in memory. Ingest makes both clouds in one pass and does the cropping, so no later stage knows about cropping.
3. **Stages hand over files in a working folder.** Blender is a separate process and needs files anyway. It also lets each stage be tested alone and its result be looked at. The folder is temporary unless the user asks to keep it.
4. **One way to run Blender.** `blender.py` in the spine builds the command with the flags `openspec/config.yaml` requires and turns a failed script into an error. Texturing and export both use it.
5. **Coordinates stay the scan's own until export.** Metres, Z up. Export alone converts to what a format expects, such as Y up in glTF. Single precision cannot hold large coordinates, so ingest shifts every scan near zero and the shift is part of both clouds. It is in whole metres, above 16,777,216 m the nearest whole number that single precision holds, so that every program can store it exactly. The model's vertices stay near zero as well. A transform in the model file moves it back to the scan's coordinates. When the user asks for a model at the origin, or the format has no transforms, as OBJ, export writes the offset to a file next to the model instead.
6. **Unseen stays unseen, except for small gaps.** Meshing removes surface that no scan point supports, but closes gaps up to a limit that follows the detail or, on a coarser scan, the distance between the points. No later stage adds geometry.
7. **No stage requires a GPU.** One may use it when it is there and must work without it.
8. **Colours are optional.** Only the pipeline knows about it: it skips texturing and hands the mesh to export. Texturing itself always has a colour cloud.

## Order

The skeleton first, as one change. Then ingest, meshing, texturing and export, each checked on the sample scan. Export can be built any time after the skeleton, since a small hand-made textured mesh is enough to test it.

## Out of scope

Aligning several scans, scans that are not PLY, removing vegetation, filling larger holes, and splitting a model into tiles or levels of detail.

## Amendments

1. **2026-12-22, from the ingest sitting.** The map took for granted that every scan has colours, and that the shift ends with the clouds. The user decided that a scan without colours gives a grey model without texturing, that a transform puts the model at the scan's own coordinates, and that an option leaves it at the origin and writes the offset to a file next to it. So the colour cloud became optional, export reads a mesh as well as a textured mesh, and it receives the shift (decisions 5 and 8). The user also added FBX as a format; it changes no boundary. No stage was filled yet. The skeleton's signatures, the definition of the model's files, and the specs `pipeline-command` and `pipeline-stage-files` have to follow; the change that builds ingest does that.
2. **2026-12-22, from the meshing sitting.** Decision 6 removed all surface without points, which leaves a roof full of small holes. The user decided to close small gaps, up to ten times the detail or, where it is larger, the distance between the points. Meshing needs the detail for that, so the working cloud records it, as it records the shift. The user's number of triangles goes from the command to meshing. The change that builds meshing brings the code and the specs `pipeline-command`, `pipeline-stage-files` and `pipeline-ingest` in line.
3. **2026-12-23, from the texturing sitting.** Decision 1 had Blender unwrap the mesh. On the church, xatlas run in blocks fills 68 % of the image and Blender 44 %, so the user decided that xatlas unwraps and Blender keeps the baking. Blender's unwrapping remains as the fallback. The user's image size goes from the command to texturing. The comparison is in [design-texturing.md](design-texturing.md). The change that builds texturing brings the code and the specs in line.
4. **2026-12-23, from planning texturing.** Decision 1 gave the position map to Blender. On the church, rays cast with Open3D gave the same positions in 3 s and 2.3 GB, where Blender took 17 to 20 s and 5.9 GB in four tiles. The user decided to use Open3D. Blender remains for the fallback of unwrapping and for export. With that, no stage uses the GPU (decision 7). No shape and no boundary changes.
5. **2026-12-23, from planning export.** Amendment 4 left the writing of every model to Blender. In a trial on the church, Blender left out 137 of 995,003 triangles in a GLB, and GLB and OBJ would have needed Blender on every machine and could not have been tested in CI. The user decided that the project's own code writes GLB and OBJ, and that Blender writes FBX, whose format has no public description. The libraries that were tried did not make this safer. Every kind of GLB is checked with the official Khronos validator in the tests. Smooth normals are worked out by export, because viewers now light the model as they do by default. The shift is rounded so that single precision holds it (decision 5). No kind of thing and no boundary changes.
