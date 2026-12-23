# Design

## Context

The user's rules are in `docs/arcs/open/scan-to-model/design-export.md`, and those on place and offset in `design-ingest.md`. This document says how the code follows them, and what trying it showed.

**About the numbers.** Unless a line says otherwise they come from throwaway trial scripts, not from the finished command. They ran on 2026-12-23 on a machine with 16 threads and 15 GB, with Blender 5.2.3, on folders kept from runs of the finished texturing. Those are real scans: the church (995,003 triangles, 8192 px), a street, a raccoon figurine of 15 cm, one tower of the church, and a stone tool without colours. "Far" means moved to 500040 4100030 812, which none of these scans has by itself.

## Goals / Non-Goals

**Goals:** a model that is exact, opens in ordinary programs, and is tested in CI as far as possible.

**Non-Goals:** other formats, an option for Z up, smaller models, and working around faults of single viewers.

## Decisions

### 1. GLB and OBJ by our own code, FBX by Blender. Waits for the user

The map gives all three to Blender. Measured on the church, far:

| | Blender, GLB | Own code, GLB | Blender, OBJ | Own code, OBJ |
| --- | --- | --- | --- | --- |
| Triangles of 995,003 | 994,866 | 995,003 | 995,003 | 995,003 |
| Largest error of a position | not compared, the order differs | 0 | 0.0005 mm | 0.00005 mm |
| The JPEG's bytes | unchanged | unchanged | copying it was not tried | unchanged |
| Time for the model file, with Blender's start | 2.8 s | 0.2 s | 1.8 s | 0.8 s |
| Peak memory | 1.07 GB | 0.78 GB | 0.56 GB | 0.78 GB |
| Size | 55.9 MB | 55.9 MB | 82 MB | 90 MB |
| Needs Blender, so CI cannot test it | yes | no | yes | no |

- **Why own code.** GLB is a small published format: a header, a JSON text and the arrays. The trial's writer has about 50 lines and needs only NumPy. The Khronos glTF validator found no error, warning or hint in three of its files. The OBJ writer exists already, in `colouring.py`. The default format would be tested completely in CI, and a user without Blender would get a model. Time and memory do not decide it.
- **What Blender loses.** It leaves out 137 triangles of the church. They are exactly the ones that lie over the same three corners as another, back to back. When it opens a model, whoever wrote it, it leaves them out as well.
- **FBX stays with Blender.** An own writer of about 60 lines worked in the trial: 0.5 s, 52 MB, exact, and three.js, F3D, assimp and both importers of Blender opened it. But the format has no public description, and the programs FBX is for, such as Unity, Unreal, Maya and 3ds Max, use Autodesk's own library, which could not be tried here. Blender's exporter has been used with them for years.
- **Other ways that lost.** Open3D writes a GLB without image, UVs and material, and says so in a warning. A package such as trimesh or pygltflib was not tried: it would be a dependency for a JSON text.

**If the answer is no,** Blender writes all three, and this changes: `glb.py` falls away and the script in `for_blender` writes GLB and OBJ too; tasks 4.1 to 4.4 are marked `blender`; the requirement "Only FBX needs Blender" falls away and every run without Blender is refused at the start; "The model holds the surface unchanged" has to allow for the triangles Blender leaves out of a GLB. Blender needs a mix of an emission and a transparent shader behind "Is Camera Ray" to ask for no light; a plain emission shader gives another request. Everything else stays.

### 2. How the parts fit together

```
export.run                                       in the command's process
  temporary folder in the working folder
  workers.alone(export.build)                    read the surface, write JPEG, GLB or OBJ;
                                                 for FBX the arrays for Blender instead
  blender.run_script(export_fbx.py)              only FBX
  offset file, if the model has one
  rename the folder to its place
```

- **`obj.py`** (spine) writes and reads the OBJ layout. `_write_obj` moves there from `colouring.py` and gets a case without UVs. `TexturedMesh.read` uses the reader. Not Open3D's reader: it returns almost three vertices for each triangle, 918,809 instead of 153,393 on the raccoon, and does not report damage. Reading the church's 90 MB took 1 s. The reader refuses a file that does not end with a line break, has a line of another form, has no triangle, or names a corner that does not exist.
- **`images.py`** (spine) writes PNG and JPEG and reads PNG, all through Open3D, and checks the end mark: `IEND` for PNG, `FF D9` for JPEG. `write_image` moves there from `colouring.py`. On `/dev/full` Open3D reported the failure for JPEGs from 64 to 8192 px, but it did not for small PNGs, so the check stays for both.
- **`glb.py`** (export) writes the GLB.
- **`for_blender/export_fbx.py`** (export) writes the FBX from an `.npz` and the JPEG.
- The temporary folder follows `texturing.run`: what is unfinished never has the final name. After placing, the pipeline removes the empty folder `model`, so a kept folder does not show it.
- Blender writes under a fixed name, and Python renames the file. So `church.FBX` keeps its name.
- **No time limit for Blender.** Its FBX export writes arrays and showed no sign of hanging: 5 s for 3 million triangles. Ctrl-C ends it.

### 3. The numbers in the files

- **Y up:** (x, y, z) becomes (x, z, -y), a rotation, so fronts stay fronts. The same in all three formats.
- **GLB:** one vertex for each pair of position and UV, found through one whole number for each pair (0.1 s). 680,426 vertices of the church become 860,449. V is `1 - v`, worked out in double precision, since a GLB counts from the top. The transform is a `translation` of [x, z, -y] of the shift in the node, in double precision.
- **No normals** in GLB and OBJ. A GLB without them asks for flat shading, and the scan's colours need none. On the grey church in three.js, flat shading showed more of the roof tiles than smoothed normals, which would add 8 MB.
- **OBJ:** nine digits, which give single precision back exactly. `vt` as they are.
- **FBX:** `bake_space_transform=True`. Without it Blender puts a rotation of -90.00000933 degrees on the model, which moves points 30 m away by 0.005 mm. The other way, vertices with Z up and a header that says so, needs every program to follow the header. assimp's converter did, but the box that its `info` command prints was in a wrong place. With Y up in the vertices there is nothing to follow. Blender calls the option experimental. In the trial it was exact: read without Blender, all positions and UVs were equal to the source and the transform was 500040 812 -4100030. `apply_scale_options="FBX_SCALE_ALL"` keeps the numbers in metres.
- **The shift fits into single precision.** Blender keeps transforms in single precision. The shift 32500041 5800031 812 came out as 32500040 in Blender's GLB and FBX, a metre off. Coordinates with a zone number in front are common in Germany and China. So ingest rounds the shift to the nearest whole number that single precision holds. Up to 16,777,216 nothing changes. Above, the vertices start at most one or two metres further from zero, and every program that computes in single precision has the right place. Two nested nodes that share the shift, or changing the bytes of Blender's file, would solve it for our file only. The FBX script also fails if Blender's transform is not exactly the shift.

### 4. The materials

- **GLB with colours:** `KHR_materials_unlit`, the extension made for this, on a material with the JPEG as base colour, metallic 0, roughness 1. A viewer that does not know it shows a lit model with the right colours. `doubleSided` on every GLB. Wrapping is clamped and smaller copies are used for distance.
- **Tried instead: the colours as emitted light,** on black, with `KHR_materials_specular` 0. In three.js and Babylon.js the picture was the same to the last pixel, and F3D shows it, which shows an unlit GLB plain white (decision 6). It lost because a program that only looks for the base colour shows a black model. Without the second extension, lights add a haze.
- **Grey:** 0.6 in GLB, which counts linearly, and 0.8 in OBJ and FBX. In a program that reads the latter as a colour of the screen, both are about 203 of 255. One that counts them linearly, as Blender does, shows FBX and OBJ a little lighter.
- **OBJ:** `Kd 1 1 1`, `Ks 0 0 0`, `illum 1`, `map_Kd`. `illum 0` stands for a constant colour and would be a request for no light. three.js, F3D and Blender all lit it the same, and Blender warned about it, so it is not used.
- **FBX:** two of Blender's functions are replaced inside the script, because no option does it:
  - `export_fbx_bin._gen_vid_path` returns `colour.jpg`. Otherwise the file contains the full path of the working folder three times, and with it the user's name. The image is inside in any case.
  - `export_fbx_bin.elem_props_template_set` gets black for `SpecularColor` and `ReflectionColor`. Blender writes white with a factor of 0, and three.js ignores the factor: the church's roof became paler by 27 of 255 on average. With black, the difference to a plain matt material is 0.4.
  Both are private and can change with Blender. The version is pinned in `nix/blender.nix`, the script fails if a name is gone, and tests marked `blender` look at the result.

### 5. The offset file

The `note` for the shift 500040 4100030 812:

> In metres. The offset is along the scan's axes, with Z up. The model file has Y up: scan x = model x + 500040, scan y = 4100030 - model z, scan z = model y + 812. In a program that turns the model so that Z is up, such as Blender: scan position = shown position + offset.

The numbers are written into the sums, with their sign: for a shift of -4, `model x - 4`. Checked on the church: the vertex 18.4083557 1.36603928 -31.1596832 of the OBJ gives y = 4100030 + 31.1596832, and the scan's vertex without the shift is 18.4083557 31.1596832 1.36603928. Blender's importer, which turns the model, shows y = 31.16. The sentence holds for GLB and FBX with `--move-to-origin` too, since all have Y up.

### 6. What other programs show

Looked at as pictures, on files of the trial. None of the programs is part of the project, and no file left the machine.

| Program | GLB near | GLB far | FBX, OBJ | Both sides | No added light |
| --- | --- | --- | --- | --- | --- |
| three.js 0.188 in headless Chromium 159 | right | right, also close up | right, lit | GLB yes; FBX and OBJ hide the back | follows it |
| Babylon.js 9.40 in headless Chromium 159 | right | **broken** | not tried | GLB yes | follows it |
| F3D 4.0.1 (VTK 9.5.2) | **plain white** with colours, right without | same as near | right, lit; FBX the same near and far, close up | yes | shows white instead |
| Blender 5.2.3, rendered with Cycles | right | **broken** | FBX broken when far, OBJ right, lit | yes | follows it |

- Seen: the church, whole from two sides, from below to see the backs, and the roof from close by, the raccoon, the street, the tower, the stone tool. The right way up, not mirrored, no missing parts, image in the right place.
- assimp 6.0.5 and the glTF validator read the files without a complaint. They show no picture.
- **F3D's white** happens with every unlit GLB that has an image, also with one Blender wrote, and goes away without the request. So it is F3D's or VTK's fault. The file is right, and the README says it.
- **Broken when far:** Blender and Babylon.js compute in single precision, which at 4,100,030 m knows only steps of 0.25 m. The church's roof becomes jagged, and the raccoon disappears completely. three.js and F3D place the camera in double precision first.
- **Not looked at,** because they cannot run here: Windows' own viewer, macOS, telephones, Unity, Unreal, Maya, 3ds Max, SketchUp and surveying programs. Nor any website.

### 7. The remark about the distance

The church in Babylon.js from close by, moved by different distances:

| Moved by | Steps of single precision there | Pixels that differ by more than 8 of 255 | Looks |
| --- | --- | --- | --- |
| 10 km | 0.001 m | 1 % | same |
| 65 km | 0.004 m | 6 % | same |
| 130 km | 0.008 m | 36 % | same at first sight |
| 500 km | 0.03 m | 70 % | wavy |
| 1000 km | 0.06 m | 63 % | jagged |
| 4100 km | 0.25 m | 67 % | rubble |

The raccoon, with a detail of 0.04 mm, is still right at 1 km (steps of 0.06 mm) and broken at 10 km (1 mm). So the measure is the detail: **the run speaks up when the step at the largest number of the shift, `numpy.spacing(float32(...))`, is wider than the detail of the working cloud.** Both are in its header. The pipeline asks `export` right after ingest, so the user can stop before the slow stages:

> The scan lies up to 4,100,030 m from zero. Some programs, such as Blender, show a model there jagged or not at all. With --move-to-origin the model stays near zero, and a file next to it says where it belongs.

The default stays: the model keeps the scan's coordinates, as the user decided.

### 8. When something goes wrong

| What | What the user reads | What is left |
| --- | --- | --- |
| Blender missing, output is FBX | before any work, exit 2: `An FBX is written with Blender, which was not found. The project's development shell provides it: run the command inside \`nix develop\`. A GLB or OBJ does not need it.` | nothing |
| Disk full in our own code | `The export stage failed: <file> could not be written: No space left on device` | nothing |
| Disk full in Blender | `The export stage failed: Blender failed on export_fbx.py: no space left on the disk. Make room and try again.` | nothing |
| Ctrl-C | `Interrupted, so no model was written.`, exit 130 | nothing |
| The command is killed | nothing | the working folder, as in every stage. Its processes end by themselves, and nothing is at the output path |
| Memory runs out | the message of `workers` | nothing |
| GLB above 4 GB | refused, with a hint at `--triangles` | nothing |

Today a full disk in Blender prints about 10,000 characters, with several tracebacks (tried). `blender.run_script` therefore looks for the system's text `No space left on device` in the output of a failed script. That also covers the fallback of unwrapping.

### 9. Time and memory

Church, trial, three runs each within 0.1 s. The Python part includes its start.

| Format | Python | Blender | Together | Peak memory | Size |
| --- | --- | --- | --- | --- | --- |
| GLB | 3.2 s | | 3.2 s | 0.75 GB | 56 MB |
| OBJ | 3.8 s | | 3.8 s | 0.75 GB | 90 MB and 27 MB for the JPEG |
| FBX | 3.1 s | 2.7 s | 5.8 s | 0.75 GB, then 0.90 GB | 65 MB |

The largest parts are reading the PNG (1.0 s), reading the OBJ (0.9 s) and writing the JPEG (0.75 s). With 3 million triangles the peak was 1.7 GB in both parts, and the sizes 105, 257 and 124 MB. With 16384 px it was 1.8 GB, and the JPEG 82 MB.

The JPEG of the church differs from the PNG by 4 of 255 at the median pixel and 22 at the 99th percentile, and is not darker or lighter on the whole.

### 10. Tests

- **`tests/models.py`** reads all three formats back without Blender, Open3D or anything from `src/`: positions, UVs, triangles, the image's bytes, transform and material. The FBX reader needs about 40 lines. Every test on content goes through it.
- **In CI:** GLB, OBJ, images, offset file, refusals, full disk, Ctrl-C and kill. For Blender's part a stand-in on the path is used, as in `tests/test_blender.py`.
- **Marked `blender`:** the content of the FBX, and Blender opening each format.
- **Time:** CI took 173 s before. Content is tested by calling the writers directly. Only a few tests start a process, about 1.3 s each. The limit for the addition is 20 s.
- **The viewers are a check by hand,** not part of the repository: they need Chromium and packages from npm. Task 6.3 says how.

## Risks / Trade-offs

- [Our GLB writer has a fault that no tried program shows] → The validator reads every kind of file the change writes. The format is stable since 2017.
- [An update of Blender renames the two replaced functions] → The script fails loudly, and the tests marked `blender` run before every push.
- [An FBX does not open well in a program that could not be tried] → It comes from Blender's own exporter. The README names what was tried.
- [The remark about the distance comes although the user's viewer copes] → It says "some programs", and changes nothing.
- [Users of F3D see a white model] → The README says so. Decision 4 has the other way, should it matter.
