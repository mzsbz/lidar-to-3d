# Design: export

The rules of the last stage: from the textured mesh, or the mesh of a scan without colours, to the model the user gets. Settled with the user on 2026-12-23. How the code does it belongs to the change that builds it.

## What a user meets

1. **The viewer lights the model as it does by default.** The file holds only the model, no lamps, and asks for nothing about light. The colours already contain the sunlight and shadows of the day of the scan, so a viewer's shading comes on top of them.
2. **A scan without colours gives a plain, neutral light grey model.**
   Both kinds have smooth normals in every format, as the user asked, so that a viewer does not shade each triangle flat.
3. **Surfaces are visible from both sides.** A scan often sees only one side of a wall, and many viewers hide the back, so the wall would disappear when seen from behind. GLB can ask for it. With FBX and OBJ it depends on the program.
4. **OBJ has Y up.** The format cannot say which way is up, so every program guesses. Y up is what Blender expects by default. Z up would match the scan and suit surveying programs, but the model would lie on its side wherever Y up is expected. The user wants a model that opens easily in viewers.
5. **The colour image is a JPEG of quality 90** in every format. Trial on the church at 8192 px: 26 MB, where the PNG has 77 MB. GLB and FBX hold it inside, OBJ has it as a file next to it.
6. **The vertices stay near zero.** In GLB and FBX a transform moves the model back to the scan's coordinates. When that is so far from zero that some programs would show the model jagged or not at all, the run says so early and names `--move-to-origin`. `--move-to-origin` leaves it out and writes the offset file. OBJ has no transforms and always gets the offset file. The rules are in [design-ingest.md](design-ingest.md).
7. **The offset file must be right for a model with Y up.** It holds the shift in the scan's axes, with Z up. Its sentence has to let a user who sees Y up get back to the scan's coordinates without guessing.

## Ruled out

- **Asking viewers for no light,** with the glTF extension `KHR_materials_unlit`. First chosen on 2026-12-23, because a viewer's light on top doubles the shadows, and dropped by the user the same day: the viewer should handle the model as it does by default. In a trial F3D 4.0.1 also showed every such GLB with an image plain white.
- **Z up in OBJ, or an option for it:** see rule 4. An option can come when someone needs it.
- **PNG in the finished model:** three times as large on the church.

## Entries

"Trial" means scripts of the planning, on the church with 1 million triangles and 8192 px unless it says otherwise. "Finished command" means the code of this change. The scans and their sources are named in [design-texturing.md](design-texturing.md), under Entries.

- **2026-12-23, built.** Planning and building export answered what was open here.
  - **The program writes GLB and OBJ itself, and Blender writes FBX.** Agreed with the user. Blender leaves out 137 triangles of the church when it writes a GLB, the ones that lie back to back with another; trimesh compresses the image a second time. GLB and OBJ need no Blender, and CI tests them completely. FBX has no public description, and Blender's exporter is the one that has been used with other programs for years. An FBX without Blender is refused before any work.
  - **Every GLB must pass the validator of the Khronos Group** without an error or a warning, in the automatic tests and in CI. It is packaged in `nix/gltf-validator.nix`.
  - **Normals are smooth everywhere:** each vertex gets the average of its triangles, weighted by their area, before vertices are split for the image. Every format has the same ones. Compared in the trial, from close by:

    | | Raccoon | Buildings | GLB of the church |
    | --- | --- | --- | --- |
    | No normals | stripes and steps | single triangles show on walls, ledges and arches | 55.9 MB |
    | **Smooth, weighted by area** | smooth | even walls, edges slightly rounded | 66.2 MB |
    | Smooth, weighted by angle | smooth | as above, with a white wedge on a plain wall | 66.2 MB |
    | Split above 45 or 60 degrees | smooth | triangles show again on ledges and arches | 74.5 or 71.0 MB |
    | Smooth, but after the split for the image | a line around the base | lines and steps at arches | 66.2 MB |

    On small folds a normal can point behind its own triangle: 0.4 % of the corners of the church (trial and finished command).
  - **The materials.** With colours: not metallic, no gloss, white under the image. Without: grey of 0.6 in GLB, which counts linearly, and 0.8 in FBX and OBJ. Blender counts the latter linearly as well and shows them a little lighter than the GLB. An FBX from Blender would name the user's folders and be paler in three.js; both are corrected in `export_fbx.py`.
  - **Y up is in the vertices of all three formats,** so no program has to follow a header.
  - **What other programs show.** Files of the finished command, except where it says trial. None left the machine.

    | Program | GLB near zero | GLB far from zero | FBX, OBJ | Back of a surface |
    | --- | --- | --- | --- | --- |
    | three.js 0.188 in Chromium 159 | right | right | right | GLB shows it, FBX and OBJ hide it |
    | Babylon.js 9.40 in Chromium 159 | right | **broken** | not tried | GLB shows it |
    | F3D 4.0.1 | right | right | right, but an OBJ of the church seen whole has stripes on its roof; the cause is not known | shows it |
    | Blender 5.2.3, rendered with Cycles | right | **broken** | right; FBX broken when far (trial) | shows it |

    "Far" is 500 km east and 4100 km north. Babylon.js and Blender compute in single precision, which knows only steps of 0.25 to 0.5 m there: the raccoon disappears or becomes flat strips. Not looked at, because they cannot run here: the viewers of Windows, macOS and telephones, Unity, Unreal, Maya, 3ds Max, SketchUp and surveying programs.
  - **When the run points out the distance:** when the steps of single precision at the largest number of the shift are wider than the detail. In the trial the church looked right in Babylon.js at 65 km, almost right at 130 km, and wavy at 500 km. The raccoon, with its detail of 0.04 mm, was right at 1 km and broken at 10 km. An OBJ, or a run with `--move-to-origin`, gets no remark.
  - **When Blender opens an FBX or OBJ,** it leaves out triangles that lie back to back with another one: 4 of the raccoon's 306,329. The files hold them.
  - **A full disk** is explained in one sentence, also when it fills up inside Blender, and leaves nothing. Tried with a small disk that was filled when export began. A written image has to have its end mark.
  - **A GLB above 4 GB** is refused with a hint at `--triangles`, because the format cannot hold it.
  - **Time and memory** of the finished command on the church, 995,003 triangles and 8192 px, 16 threads, measured by `tests/check_sample_scan.py`:

    | Format | Time | Peak memory of all processes | Size |
    | --- | --- | --- | --- |
    | GLB | 4.2 s | 1.45 GB | 66.2 MB |
    | FBX | 7.6 s | 0.87 GB | 64.7 MB |
    | OBJ | 5.1 s | 0.73 GB | 127.9 MB, and 26.7 MB for the image |

    FBX and OBJ were measured with the stage alone, the GLB inside the whole command. The JPEG differs from the image of the textured mesh by 3.2 of 255 on average. With 3 million triangles the peak was 1.7 GB in Python and 1.9 GB in Blender (trial).
