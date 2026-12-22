# Design

## Context

Region: the spine, plus the boundary of every other region in `docs/arcs/open/scan-to-model/map.md`. No stage has a design document yet, so this document settles only what crosses a boundary. Where a question belongs to a stage, it is listed under Non-Goals with the stage that answers it.

Tried on 2026-12-22 with files of the size the real scan produces:

| File | Size | Result |
| --- | --- | --- |
| Cloud, binary PLY, float positions and 8-bit colours, shift in a comment, 30.5 million points | 458 MB | Open3D reads it in 3.6 s and ignores the comment |
| Mesh, binary PLY, 1 million triangles | 19 MB | Blender imports it in 0.1 s, positions and axes unchanged |
| Textured OBJ, 1 million triangles | 56 MB | Blender exports in 0.1 s and imports in 0.5 s, unchanged with forward Y and up Z given |

Also tried: Blender 5.2 exits 1 for a script that raises and for one that does not exist, prints the traceback on stderr, and raises inside the script when an import fails. Importing Open3D takes 1.2 s. `argparse` accepts six negative numbers after `--crop`, and also accepts `nan`.

## Goals / Non-Goals

**Goals:**

- A later change can fill in one stage by editing that stage's module, its Blender script and its tests.
- Everything the skeleton promises can be tested in CI, without Blender, except that Blender really behaves as assumed.

**Non-Goals**, each left to the design sitting of the stage named:

- Ingest: how the scan is read in pieces and thinned, when a shift is needed and how the user learns of it, what happens to a scan without colours or a box without points.
- Meshing: normals. The working cloud promises none.
- Texturing: image size, unwrapping, the position map's format.
- Export: axis conversion and materials. Whether a model could carry the shift.

## Decisions

### 1. Modules and who calls whom

```
cli.main ──> pipeline.run ──> ingest.run ──> meshing.run ──> texturing.run ──> export.run
                                                                 └── blender.run_script ──┘
```

| Module | Holds |
| --- | --- |
| `__init__.py` | `LidarTo3dError` (a failure the user can understand), its subclass `InputError` (refused before work), and `StageNotBuiltError` |
| `cli.py` | `main(argv=None) -> int`: options, messages, exit codes. No rules of its own |
| `pipeline.py` | `Stage`, `run(scan, output, crop=None, keep_work=False)` |
| `blender.py` | `run_script(script, *args) -> str`, `BlenderError` |
| `ingest.py` | `WorkingCloud`, `ColourCloud`, `CropBox`, `check_scan(path)`, `run(scan, crop, work)` |
| `meshing.py` | `Mesh`, `run(cloud, work)` |
| `texturing.py` | `TexturedMesh`, `run(mesh, colours, work)` |
| `export.py` | `ModelFormat`, `Model`, `run(textured, work, name)` |

The errors live in the package root because stages raise them and may import neither the pipeline nor each other's functions.

`Stage` and `ModelFormat` are `StrEnum`s, each defined once in the module that owns it: the pipeline owns the order of the stages, export owns the formats. The accepted extensions, the help text and the messages are derived from them. A stage does not state its own name. The pipeline knows which stage it is calling and adds the name to any failure.

### 2. A shape is a class owned by the writing stage

Each shape is a small frozen dataclass that holds a path and knows its fixed name in the working folder. A reader imports the class and calls its methods, which the map allows: it is the shape, not a function of the stage.

| Shape | In the working folder | Python side |
| --- | --- | --- |
| `WorkingCloud` | `working-cloud.ply` | `write(work, points, shift)`, `read()`, `shift` |
| `ColourCloud` | `colour-cloud.ply` | `write(work, points, colours, shift)`, `read()`, `shift` |
| `Mesh` | `mesh.ply` | `write(work, vertices, triangles)` |
| `TexturedMesh` | `textured-mesh/mesh.obj`, `mesh.mtl`, `colour.png` | `check()` |
| `Model` | `model/<name the user chose>` and companions | `files`, `check()` |

Clouds and meshes are written by Python, so `write` is the only way to make one and refuses invalid content. Textured mesh and model are written by Blender scripts, so the pipeline calls `check()` on them after the stage: every file exists and is not empty.

**Why PLY and OBJ.** Any viewer opens them, which the map wants for looking at a stage's result. NumPy arrays would be simpler to write, but no viewer opens them. A `.blend` file could not be written by hand in a test, nor read without Blender. A PLY with UVs would split vertices along the seams, so shading would show them.

**Why our own PLY writer.** It is a header and one structured NumPy array. Open3D's writer stores doubles, twice the size, and cannot add the shift.

### 3. The shift is a comment in both clouds

`comment shift <x> <y> <z>`, always present, written so that a double survives the round trip. A separate file could get lost or belong to another run. Reading a cloud without it is an error.

The mesh and textured mesh do not repeat it, because their readers need only positions that match the colour cloud. The pipeline holds both clouds during the whole run, so telling the user about a shift later needs no change to a shape.

### 4. `load_point_cloud` goes, its check stays

A public function that loads any path whole invites use on the scan. Between stages, reading a whole cloud is right: those files are the thinned ones. So `WorkingCloud.read()` and `ColourCloud.read()` return an Open3D cloud and raise when the file is damaged. Open3D itself only logs a warning. It returns no points, or, for a binary file that ends early, the full number of them with leftover memory in the gap, so checking for an empty result is not enough. `read()` therefore also requires exactly the properties of its shape, and a file size that matches the header and the number of points. No other function in `ingest.py` loads points.

### 5. Checks before the run

`pipeline.run` checks in this order: scan, format, output folder, existing files. It then creates the working folder, which also proves that the output folder can be written to. `CropBox` validates itself when created. All of them raise `InputError`, which `cli.py` passes to `parser.error`, so a refusal looks like any other usage error and exits 2.

`check_scan` reads only the header: the magic line, a known format, `end_header` within the first 1 MB, and a vertex element with x, y, z and a count above zero. Damage further in is found by ingest while it reads. The same header reader serves the clouds' shift.

Refusing existing files, rather than replacing them, protects an unrelated `church.png` next to `church.obj`, and makes cleaning up after a failure safe: whatever the run placed was not there before.

### 6. Working folder next to the output, files moved at the end

The folder is `<name>-work-<random>`, made with `tempfile.TemporaryDirectory` in the output's folder, with `delete` off for `--keep-work`.

- It is on the same file system, so placing a file is one rename and never a half-written copy.
- `/tmp` may be held in memory, which this machine cannot spare for a gigabyte of clouds.
- A random part means two runs never collide and nothing has to be refused or emptied.

Export writes to `model/` inside the folder, under the user's file name, since an OBJ refers to its companions by name. The pipeline then renames the companions into place and the main file last. Just before each rename it checks again that nothing is at the target, because a rename would silently replace a file that appeared during the run. If that check or a rename fails, it removes the ones already placed. Ctrl-C arrives as `KeyboardInterrupt` and takes the same path. It can also come after placing, while the working folder is deleted: the run then removes the placed files and finishes deleting the folder. Any other failure to delete the folder leaves the finished model alone.

### 7. Unbuilt stages

A stub's `run` has its final signature and raises `StageNotBuiltError`. The pipeline turns that into the message for the user. A run goes as far as the built stages reach, so with `--keep-work` a stage can be tried on the real scan as soon as it is built.

*Alternative:* refuse at the start while any stage is missing. That would spare a wait, but would block the arc's own way of checking each stage on the sample scan. `NotImplementedError` is not used, because a library could raise it inside a finished stage.

Whoever fills the last stage deletes `StageNotBuiltError`, its handling and its requirement.

### 8. Running Blender

`run_script` runs `blender --background --factory-startup --python-exit-code 1 --python <script> -- <args>` and returns what Blender printed. stdout and stderr are read as one stream, because the traceback comes on stderr and the script's own prints on stdout. On a non-zero exit it raises `BlenderError` with the whole output. There is no time limit: a bake may take long, and Ctrl-C stops Blender too.

Blender is looked for when it is first needed. Checking before the run would report a missing Blender in CI, where the honest answer is that ingest is not built.

Blender scripts will live in `src/lidar_to_3d/blender_scripts/`, so they are installed with the package, and get their paths as arguments. The first stage that needs one creates the folder and excludes it from pyright, which cannot resolve `bpy`. The skeleton has none.

### 9. Tests

`tests/scene.py` builds one scene in every shape: a rectangle of 2 by 3 m, upright, away from the origin, with a different colour in each corner. Swapped axes, mirrored images and wrong colours all show in it. One function per shape writes it into a folder, plus one for an ASCII scan like the sample. Nothing is committed as a file.

| What | Marker |
| --- | --- |
| Command, refusals, stage order, cleanup, placing files. Built stages are replaced by functions that write the scene | none |
| Writing and reading shapes, both vocabularies | none |
| `run_script` against a small stand-in `blender` shell script: command line, error text, missing command | none |
| Real Blender: failure output, arguments, importing the scene's mesh and textured mesh | `blender` |
| Existing bake test | `blender` and `gpu` |

The stand-in proves what our code sends and reports. Only the marked tests prove that Blender reacts as assumed.

## Risks / Trade-offs

- [The stage signatures turn out wrong for a stage] → A stage may add to a shape it owns. Changing one another stage reads goes back to the map.
- [Working files next to the output are slow if that folder is on a Windows drive under WSL] → Accepted. The user picks the folder, and `/tmp` could run out of memory instead.
- [`kill` or a power cut leaves the working folder behind] → Its name says what it is, and nothing is at the output path.
- [Refusing existing files is tedious when repeating a run] → The user deletes the file or picks another name. An overwrite option can be added without breaking anything.
- [A failure deep in a long bake prints all of Blender's output] → Accepted. A cut could hide the cause.
- [The two Blender tests lose their time limits when they use `run_script`] → Accepted. A hanging Blender would be noticed in the local gates, the only place they run.
