# Design

## Context

The user's rules are in `docs/arcs/open/scan-to-model/design-export.md`, and those on place and offset in `design-ingest.md`. This document says how the code follows them, and what trying it showed.

**About the numbers.** Unless a line says otherwise they come from throwaway trial scripts, not from the finished command. They ran on 2026-12-23 on a machine with 16 threads and 15 GB, with Blender 5.2.3, on folders kept from runs of the finished texturing. Those are real scans: the church (995,003 triangles, 8192 px), a street, a raccoon figurine of 15 cm, one tower of the church, and a stone tool without colours. The comparison of normals and the validator followed on the same day. "Far" means moved to 500040 4100030 812, which none of these scans has by itself.

## Goals / Non-Goals

**Goals:** a model that is exact, opens in ordinary programs, and is tested in CI as far as possible, with the official validator for GLB.

**Non-Goals:** other formats, an option for Z up, smaller models, and working around faults of single viewers.

## Decisions

### 1. GLB and OBJ by our own code, FBX by Blender

The map gave all three to Blender. The user agreed on 2026-12-23 to change that; the parent session writes the amendment to `map.md`, and task 1.1 checks that it is there. Compared on the church, far, before normals were added:

| | Blender | trimesh 5.2.6 | pygltflib 1.16.5 | Own code |
| --- | --- | --- | --- | --- |
| Triangles of 995,003 in the GLB | 994,866 | 995,003 | 995,003 | 995,003 |
| Positions and UVs in the GLB | not compared, the order differs | exact | exact | exact |
| Transform | exact up to 16,777,216 m | exact | exact | exact |
| The JPEG in the GLB | unchanged | **compressed again**, 26.7 to 15.1 MB | unchanged | unchanged |
| Khronos validator, GLB | not run | 3 hints, no error | clean | clean |
| Time for the GLB | 2.8 s with its start | 1.3 s | 0.16 s | 0.2 s |
| OBJ | 995,003 triangles, positions within 0.0005 mm | the material became 0.4 grey with a gloss of 0.4 under the image | does not write OBJ | 995,003 triangles, positions within 0.00005 mm |
| Runs in CI | no | yes | yes | yes |

- **Why own code.** GLB is a small published format: a header, a JSON text and the arrays. The trial's writer has about 50 lines and needs only NumPy. The OBJ writer exists already, in `colouring.py`. The default format is tested completely in CI, and a user without Blender gets a model.
- **What Blender loses.** It leaves out 137 triangles of the church when it writes a GLB from its import of the mesh. They are exactly the ones that lie over the same three corners as another, back to back. When it opens an FBX or OBJ, whoever wrote it, it leaves them out as well. A GLB it opened completely.
- **trimesh** would compress the image a second time and change the OBJ's material. Whether its options avoid this was not tried.
- **pygltflib** writes only the JSON and the container. The arrays, offsets and lengths would still be laid out by our code, so it saves a few lines and costs a dependency. Its last release is from July 2025.
- **Open3D** writes a GLB without image, UVs and material, and says so in a warning.
- **FBX stays with Blender.** An own writer of about 60 lines worked in the trial: 0.5 s, 52 MB, exact, and three.js, F3D, assimp and both importers of Blender opened it. But the format has no public description, and the programs FBX is for, such as Unity, Unreal, Maya and 3ds Max, use Autodesk's own library, which could not be tried here. Blender's exporter has been used with them for years.

### 2. How the parts fit together

```
export.run                                       in the command's process
  temporary folder in the working folder
  workers.alone(export.build)                    read the surface, work out the normals,
                                                 write JPEG, GLB or OBJ;
                                                 for FBX the arrays for Blender instead
  blender.run_script(export_fbx.py)              only FBX
  offset file, if the model has one
  rename the folder to its place
```

- **`obj.py`** (spine) writes and reads the OBJ layout. `_write_obj` moves there from `colouring.py` and gets normals and a case without UVs. The textured mesh stays as it is, without normals. `TexturedMesh.read` uses the reader. Not Open3D's reader: it returns almost three vertices for each triangle, 918,809 instead of 153,393 on the raccoon, and does not report damage. Reading the church's 90 MB took 1 s. The reader refuses a file that does not end with a line break, has a line of another form, has no triangle, or names a corner that does not exist.
- **`images.py`** (spine) writes PNG and JPEG and reads PNG, all through Open3D, and checks the end mark: `IEND` for PNG, `FF D9` for JPEG. `write_image` moves there from `colouring.py`. On `/dev/full` Open3D reported the failure for JPEGs from 64 to 8192 px, but it did not for small PNGs, so the check stays for both.
- **`normals.py`** (export) works out one normal for each vertex (decision 4).
- **`glb.py`** (export) writes the GLB.
- **`for_blender/export_fbx.py`** (export) writes the FBX from an `.npz`, with the normals in it, and the JPEG.
- The temporary folder follows `texturing.run`: what is unfinished never has the final name. After placing, the pipeline removes the empty folder `model`, so a kept folder does not show it.
- Blender writes under a fixed name, and Python renames the file. So `church.FBX` keeps its name.
- **No time limit for Blender.** Its FBX export writes arrays and showed no sign of hanging: 5 s for 3 million triangles. Ctrl-C ends it.

### 3. The numbers in the files

- **Y up:** (x, y, z) becomes (x, z, -y), a rotation, so fronts stay fronts. The same in all three formats.
- **GLB:** one vertex for each pair of position and UV, found through one whole number for each pair (0.1 s). 680,426 vertices of the church become 860,449. V is `1 - v`, worked out in double precision, since a GLB counts from the top. The transform is a `translation` of [x, z, -y] of the shift in the node, in double precision.
- **OBJ:** nine digits, which give single precision back exactly. `vt` as they are. Normals have four digits, so they are right to 0.01 degrees. Each corner names its position, UV and normal.
- **FBX:** `bake_space_transform=True`. Without it Blender puts a rotation of -90.00000933 degrees on the model, which moves points 30 m away by 0.005 mm. The other way, vertices with Z up and a header that says so, needs every program to follow the header. assimp's converter did, but the box that its `info` command prints was in a wrong place. With Y up in the vertices there is nothing to follow. Blender calls the option experimental. In the trial it was exact: read without Blender, all positions and UVs were equal to the source and the transform was 500040 812 -4100030. `apply_scale_options="FBX_SCALE_ALL"` keeps the numbers in metres.
- **The shift fits into single precision.** Blender keeps transforms in single precision. The shift 32500041 5800031 812 came out as 32500040 in Blender's GLB and FBX, a metre off. Coordinates with a zone number in front are common in Germany and China. So ingest rounds the shift to the nearest whole number that single precision holds. Up to 16,777,216 nothing changes. Above, the vertices start at most one or two metres further from zero, and every program that computes in single precision has the right place. Two nested nodes that share the shift, or changing the bytes of Blender's file, would solve it for our file only. The FBX script also fails if Blender's transform is not exactly the shift.

### 4. Smooth normals

Viewers light the model, so its normals decide how the surface looks. The user expects smooth ones, and the pictures agree. Compared in trials on the church, the street and the raccoon with colours, and on the church and a stone tool in grey, whole and from close by, with the same camera and light. Whole, there is hardly a difference. From close by:

| | Raccoon | Buildings | GLB of the church |
| --- | --- | --- | --- |
| No normals: each triangle has its own shade | stripes and steps on the muzzle, the neck and the white base | single triangles show on plain walls, on ledges and in arches | 55.9 MB |
| **Smooth everywhere, weighted by area** | smooth | walls are even; edges look slightly rounded, over the width of one triangle | 66.2 MB |
| Smooth, weighted by angle | smooth | as above, but a white wedge on a plain wall, where a tiny triangle is folded over | 66.2 MB |
| Split where triangles meet at more than 45 or 60 degrees | smooth | triangles show again on ledges and arches | 74.5 or 71.0 MB |
| Smooth, worked out after the split for the UVs | a line around the base | lines and steps at arches | 66.2 MB |

- **Smoothing does no real damage to buildings.** The corners of the tower and the arches stay readable, and nothing turns dark. The scan's own noise makes neighbouring triangles meet at a median of 8.2 degrees on the church, 5.3 on the street and 2.7 on the raccoon. Splitting at an angle keeps that noise at every ledge, so it loses, and it is more code.
- **The rule.** A vertex's normal is the sum of the cross products of its triangles, which weights them by area, brought to length 1. It is worked out on the mesh's own vertices, and the vertices that are split for the UVs copy it. So both sides of a patch's edge have the same normal.
- **When the sum is nothing.** Triangles back to back cancel each other: at 21 of 680,426 vertices of the church, 9 of the street, none of the raccoon. There, when the sum is shorter than a millionth of what was added, the vertex takes the normal of its largest triangle. A vertex whose triangles have no area, or that has none, points up. A trial without this rule failed the validator, which demands length 1, on the church with very few triangles; with the rule it passed.
- **0.4 % of the church's corners get a normal that points behind their own triangle,** on small folds. They are 0.07 % of the surface. No weighting avoids it: by angle it is 0.3 % and 0.06 %.
- **Backs.** A surface seen from behind was as bright with smooth normals as with each triangle's own, to 0.1 of 255 on average, in three.js, Babylon.js, F3D and Blender. So they all turn the normal round for the back, where they show it (decision 7).
- **FBX gets the same normals, not Blender's own.** Blender weights by angle. They go in as the attribute `custom_normal` on the points. Read without Blender, every normal in the FBX was equal to ours, and the file has the size it had with Blender's own, 64.7 MB. `normals_split_custom_set_from_vertices` lost: some corners were 90 degrees off, and the file was 5 MB larger.
- **Blender keeps them when it opens a file.** On the church no compared corner of the GLB or FBX was more than 0.8 degrees off, and 450 in the OBJ were more than 1. All 2,985,009 corners of the GLB were compared, and 84 % of those of FBX and OBJ, where Blender's positions could be matched. On the raccoon 25 to 39 of 918,987 were more than 1 degree off.
- **Cost on the church:** 0.3 s. The GLB grows from 56 to 66 MB and the OBJ from 90 to 128 MB. The FBX does not grow.

### 5. The materials

- **GLB with colours:** the JPEG as base colour, metallic 0, roughness 1, `doubleSided`. Nothing about light, no lamp and no extension, as the user decided: the viewer shows the model as it does by default. Wrapping is clamped and smaller copies are used for distance.
- **Dropped: asking for no light** with `KHR_materials_unlit`. The colours already contain the light of the day of the scan, so it was planned at first. The user wants the viewer's default. F3D 4.0.1 also showed every such GLB with an image plain white.
- **Grey:** 0.6 in GLB, which counts linearly, and 0.8 in OBJ and FBX. In a program that reads the latter as a colour of the screen, both are about 203 of 255. One that counts them linearly, as Blender does, shows FBX and OBJ a little lighter.
- **OBJ:** `Kd 1 1 1`, `Ks 0 0 0`, `illum 1`, `map_Kd`.
- **FBX:** two of Blender's functions are replaced inside the script, because no option does it:
  - `export_fbx_bin._gen_vid_path` returns `colour.jpg`. Otherwise the file contains the full path of the working folder three times, and with it the user's name. The image is inside in any case.
  - `export_fbx_bin.elem_props_template_set` gets black for `SpecularColor` and `ReflectionColor`. Blender writes white with a factor of 0, and three.js ignores the factor: the church's roof became paler by 27 of 255 on average. With black, the difference to a plain matt material is 0.4.

  Both are private and can change with Blender. The version is pinned in `nix/blender.nix`, the script fails if a name is gone, and tests marked `blender` look at the result.

### 6. The offset file

The `note` for the shift 500040 4100030 812:

> In metres. The offset is along the scan's axes, with Z up. The model file has Y up: scan x = model x + 500040, scan y = 4100030 - model z, scan z = model y + 812. In a program that turns the model so that Z is up, such as Blender: scan position = shown position + offset.

The numbers are written into the sums, with their sign: for a shift of -4, `model x - 4`. Checked on the church: the vertex 18.4083557 1.36603928 -31.1596832 of the OBJ gives y = 4100030 + 31.1596832, and the scan's vertex without the shift is 18.4083557 31.1596832 1.36603928. Blender's importer, which turns the model, shows y = 31.16. The sentence holds for GLB and FBX with `--move-to-origin` too, since all have Y up.

### 7. What other programs show

Looked at as pictures, on files of the trial with the normals and materials above. None of the programs is part of the project, and no file left the machine.

| Program | GLB near | GLB far | FBX, OBJ | Back of a surface |
| --- | --- | --- | --- | --- |
| three.js 0.188 in headless Chromium 159 | right | right, also close up | right | GLB shows it, FBX and OBJ hide it |
| Babylon.js 9.40 in headless Chromium 159 | right | **broken** | not tried | GLB shows it |
| F3D 4.0.1 (VTK 9.5.2) | right | right, also close up | right | shows it |
| Blender 5.2.3, rendered with Cycles | right | **broken** | right; FBX broken when far | shows it |

- Seen: the church, whole, the roof, tower, ledges and walls from close by, and walls and roof from behind; the street; the raccoon; and the tower in an earlier round. In grey, the church and the stone tool in three.js. The right way up, not mirrored, no missing parts, image in the right place.
- assimp 6.0.5 read all three formats without a complaint. It shows no picture.
- **Broken when far:** Blender and Babylon.js compute in single precision, which at 4,100,030 m knows only steps of 0.25 m. The church's roof becomes jagged. The raccoon disappears in Babylon.js and is two flat strips in Blender. three.js and F3D place the camera in double precision first.
- **Not looked at,** because they cannot run here: Windows' own viewer, macOS, telephones, Unity, Unreal, Maya, 3ds Max, SketchUp and surveying programs. Nor any website.

### 8. The remark about the distance

The church in Babylon.js from close by, moved by different distances. These pictures were made before the light and the normals changed, which does not touch the positions:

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

### 9. When something goes wrong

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

### 10. Time and memory

Church, trial with normals, three runs each within 0.4 s. The Python part includes its start.

| Format | Python | Blender | Together | Peak memory | Size |
| --- | --- | --- | --- | --- | --- |
| GLB | 3.9 s | | 3.9 s | 0.8 GB | 66 MB |
| OBJ | 4.8 s | | 4.8 s | 0.8 GB | 128 MB and 27 MB for the JPEG |
| FBX | 3.6 s | 3.1 s | 6.7 s | 0.8 GB, then 0.95 GB | 65 MB |

The largest parts are reading the PNG (1.0 s), reading the OBJ (0.9 s) and writing the JPEG (0.75 s). With 3 million triangles the peak was 1.7 GB in Python and 1.9 GB in Blender, and the sizes 130, 367 and 124 MB. With 16384 px, tried without normals, it was 1.8 GB, and the JPEG 82 MB.

The JPEG of the church differs from the PNG by 4 of 255 at the median pixel and 22 at the 99th percentile, and is not darker or lighter on the whole.

### 11. Tests

- **The Khronos glTF validator runs in the automatic tests, in CI too.** It is the official one, version 2.0.0-dev.3.10, Apache-2.0. Every kind of GLB the tests write must give no error **and no warning**. Tried on a church GLB with one defect at a time: an index out of range, a NaN, a cut file and a normal of length 0 or 0.9 each gave an error, but a broken image only a warning. A triangle that names a corner twice is only an info, which is allowed.
- **How it gets there.** `nix/gltf-validator.nix` fetches the archive of the npm package `gltf-validator` by its hash and puts a command `gltf_validator` around it, which prints the report as JSON. It runs on the `nodejs-slim` of the flake's own nixpkgs. No npm, no lock file and no second package manager. Built in a trial, it adds 378 KB: `pyright` brings the same Node into both shells already. It must not use the `node` that happens to be on the path. That one is the machine's own, not the flake's. A church GLB takes 0.4 s.
- **The native program lost.** Khronos also publishes a Linux binary of 2 MB. Once patched for Nix it no longer contains its own code: it printed nothing and **ended with 0 for every file, also the broken ones**. Started through Nix' loader it does not run at all. So the tests read the report and check the version in it, and never go by the exit code. A missing validator fails the test.
- **OBJ and FBX have no official open validator.** For OBJ, `trimesh` reads the file back as an independent reader. It is a development dependency only (MIT, 2.4 MB, needs only NumPy). Tried with 5.2.6 on the church and the raccoon, and on five small triangles with normals and no UVs, among them two back to back, one that names a corner twice and one without area: every triangle in order, positions exact, normals within the four digits. It reads the GLB exactly as well. **Not with `maintain_order=True`:** then the UVs of the OBJ were silently wrong. It does not read the image without Pillow, so the tests compare the JPEG's bytes themselves.
- **For FBX, `tests/models.py`** has a small reader of our own, about 40 lines, without Blender. It also takes the JSON and the image's bytes out of a GLB. Blender opening the file is the second check.
- **In CI:** GLB, OBJ, normals, images, offset file, refusals, full disk, Ctrl-C and kill. For Blender's part a stand-in on the path is used, as in `tests/test_blender.py`.
- **Marked `blender`:** the content of the FBX, and Blender opening each format.
- **Time:** CI took 173 s before. Content is tested by calling the writers directly. Only a few tests start a process, about 1.3 s each. The limit for the addition is 20 s.
- **The viewers are a check by hand,** not part of the repository: they need Chromium and packages from npm. Task 6.3 says how.

## Risks / Trade-offs

- [Our GLB writer has a fault that no tried program shows] → The official validator and an independent reader look at every kind of file in CI. The format is stable since 2017.
- [An update of Blender renames the two replaced functions or changes `custom_normal`] → The script fails loudly, and the tests marked `blender` run before every push.
- [An FBX does not open well in a program that could not be tried] → It comes from Blender's own exporter. The README names what was tried.
- [A viewer's light comes on top of the shadows in the scan's colours] → The user's decision: the viewer shows the model as it does by default.
- [Sharp edges look slightly rounded from close by] → Decision 4 has the comparison. The positions are untouched.
- [The remark about the distance comes although the user's viewer copes] → It says "some programs", and changes nothing.
