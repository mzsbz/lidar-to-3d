# Design

## Context

Region: texturing, plus what amendment 3 in `docs/arcs/open/scan-to-model/map.md` requires in the spine. The rules are in `design-texturing.md` beside it and are not repeated here. This document says how the code keeps them.

Measured on 2026-12-23 with throwaway scripts, 16 processors, 15 GB of memory, RTX 4080, xatlas 0.0.11, Open3D 0.20, Blender 5.2.3. The church is the sample scan's mesh, 995,015 triangles on 5,041 m2, with its colour cloud of 34.6 million points.

| Step on the church, 8192 px | Time | Peak memory |
| --- | --- | --- |
| xatlas, 16 blocks | 30 to 32 s | 1.1 GB |
| Blender bakes the positions, four tiles | 20 s on the GPU, 17 s on the processor | 5.9 GB |
| Read the colour cloud, build the search | 14 s | 3.9 GB |
| Colour 45 million pixels | 6 s | 3.2 GB |
| Spread the colour | 9 s | 2.4 GB |
| Write the PNG (73 MB) and the OBJ (about 90 MB) | 9 s | 2.4 GB |

The figures of the bake and the colouring include the pages of the position map, which the system can take back.

## Goals / Non-Goals

**Goals:**

- One path through the code for every mesh, from two triangles to several million, from millimetres to kilometres.
- What a test in CI cannot see, because CI has no Blender, is small.

**Non-Goals:**

- The JPEG in the model, and whether a viewer shows both sides of the surface. Both are export's.
- A sharper image than the points allow. Where points are further apart than pixels, each point is a spot of one colour, as rule 3 of `design-texturing.md` says.

## Decisions

### 1. Modules and boundaries

| Module | Holds |
| --- | --- |
| `texturing.py` | `TexturedMesh`, `check_size`, `run`, which calls the steps, chooses the fallback and prints |
| `unwrapping.py` (new) | What both methods get, blocks, xatlas, the check of a result, the time limit |
| `colouring.py` (new) | From the position map and the colour cloud to the image and the OBJ |
| `for_blender/texturing.py` (new) | The script Blender runs, with the two tasks `unwrap` and `bake`. The only file here that imports `bpy`, and nothing in `src/` imports it |
| `workers.py` | Gains `alone_within`, which is `alone` with a time limit |
| `blender.py` | Gains the time limit, the end with the command, and the message about memory |
| `meshing.py` | `Mesh.read()`, see below |

| Function | Signature |
| --- | --- |
| `texturing.run` | `(mesh, colours, size, work) -> TexturedMesh` |
| `pipeline.run` | gains `texture_size=8192` after `triangles` |
| `run_script` | `(script, *args, seconds=None) -> str` |
| `Mesh.read` | `() -> (vertices in single precision, triangles)` |

`Mesh.read` is new in meshing's module. The file does not change, so no shape changes: it is the reader that both clouds already have, and export will use it for grey models. It reads the layout that `Mesh.write` writes with NumPy, checks that the file has exactly the size its header implies and that every index names a vertex, and names the file otherwise. Open3D's reader is not used, because it returns an empty or partly arbitrary mesh for a damaged file.

`nearest.py` now serves two stages.

### 2. The steps, and what runs where

| Step | Runs in |
| --- | --- |
| Read the mesh, prepare it for unwrapping, xatlas, check the result | `workers.alone_within` |
| Only if that failed: Smart UV Project and Pack Islands | Blender, with the same limit |
| Bake the positions | Blender |
| Colour, spread, write PNG, OBJ and MTL | `workers.alone` |

The command's own process only waits, so Ctrl-C works at any moment. xatlas and Open3D do not let Python react during a call.

Files between the steps lie in a folder of their own inside the working folder, made with `TemporaryDirectory`, so they are gone after success, failure and Ctrl-C, also with `--keep-work`. The position map never leaves texturing, as the map says. It is N x N x 3 numbers in single precision without a header, first row at V = 0: 0.8 GB at 8192 px, 3.2 GB at 16384 px. The command makes the file at its full size with `posix_fallocate` before Blender starts. Otherwise a full disk would end Blender with SIGBUS and no message.

### 3. Unwrapping with xatlas

1. **Leave out triangles without area:** those that name a corner twice, and those below a ten-millionth of the average area. xatlas gives them no patch, and Blender hangs on some (decision 4). When none is left, the stage stops with a message.
2. **Scale the mesh** around its middle so that the average triangle has the area 1. xatlas has fixed limits of about 1e-7 for areas. A ball of 1 mm radius got no UVs at all, and a rectangle of 2 by 3 mm an image of 26 pixels. Scaled, the rectangle came out the same at 0.00001, 0.001, 1 and 1000 times its size, and the ball was filled to 47 to 63 % at every size. On the church the triangles without a patch went from 1 to 0.
3. **Blocks:** halve the triangles along the longest side of their middles until no block has more than 62,500. The time grows faster than a block's size:

   | Triangles | 1 block | 2 | 4 | 8 |
   | --- | --- | --- | --- | --- |
   | 60,000 | 10.2 s | 4.9 s | 3.5 s | 2.9 s |
   | 125,000 | 21.9 s | 10.7 s | 9.3 s | 5.7 s |
   | 250,000 | 54.6 s | 21.7 s | 14.1 s | 10.3 s |

   The church gets 16 blocks. With 4, 8 and 32 it took 73, 46 and 30 s, all between 67 and 68 % filled.
4. **Options:** `resolution` the size asked for, `padding` 2, `bilinear` off, and `max_chart_area` 1/64 of the whole area. The last one is new. Without it a rough street of 1000 by 10 m became one patch and used 1 % of the image, with it 70 %. The church stays at 67.7 %, a ball gains, a box does not change.
5. **Scale the result** to the size asked for: UVs are divided by the longer side of what xatlas returned. Then keep them within 0 and 1.
6. **Check it:** one image, all numbers finite, and at least 99.9 % of the triangles handed in have a patch. Otherwise it counts as failed.

**The padding holds after scaling down.** xatlas leaves at least four empty pixels between patches at padding 2, and the atlas for 8192 came out at 8689 x 8697, so they shrink to 94 %. Counted on the church's final image, patches have at least four empty pixels between them, and at 512 px still one. Two million random places on the surface, read by blending four pixels, never touched a pixel of another patch, at 512, 1024, 2048, 4096, 8192 and 16384 px. Padding 1 also passed and would make a pixel cover 4 % less, but leaves nothing for the smaller copies of an image that viewers make. Padding 4 costs 12 % of the image.

When the scaling leaves less than one pixel between patches, below a quarter, the run goes on and says it. On the church that would begin just below 512 px.

### 4. The fallback in Blender

The same prepared mesh, Smart UV Project at 66 degrees, islands scaled to the same density, then Pack Islands with exact shapes (`CONCAVE`), as in the comparison. 17 s and 1.8 GB on the church, 53 s and 5.8 GB on 4 million triangles.

- **It can hang.** With one triangle that names a corner twice, or whose corners lie in one place, Smart UV Project did not return within 9 minutes on a ball of 1,520 triangles. Without such triangles it took 2 s. Decision 3 leaves them out, and the call has a time limit all the same.
- **The margin can eat the image.** With 115,000 islands and a margin of 2 px at 1024 px, all islands shrank to nothing and UVs reached 1.9. So the script tries margins of 2, 1 and 0.5 px and takes the first that leaves all UVs within 0 and 1 and the islands with an area. At 0.5 px no blending across patches was found at 1024 px. If none works, the script fails. 20,000 separate triangles at 512 px need 1 px.

### 5. Time limits

**60 s plus 240 s for each million triangles**, for xatlas and for the fallback.

| Measured with xatlas | Time | Limit |
| --- | --- | --- |
| 2 to 10,000 triangles, 512 to 16384 px | up to 2.6 s | 60 to 62 s |
| Church, 4 or 16 processors | 29 to 32 s | 299 s |
| Church, 2 processors | 48 s | 299 s |
| Church, 1 processor | 90 s | 299 s |
| Church with every triangle cut into four, 4 million | 59 s | 1,015 s |

So a machine three times slower with a single processor still finishes. A hang costs five minutes on the church and one minute on a small scan, after which the run goes on by itself.

The hang that users report did not appear in 600 runs on small random shapes under WSL. So a test puts a function that never returns in xatlas's place.

`workers.alone_within(seconds, function, ...)` waits on the pipe with a limit and then ends the process like Ctrl-C does. It raises `TookTooLongError`, a `LidarTo3dError`. Every `LidarTo3dError` from this step leads to the fallback: a hang, a crash, no memory, an unusable result. An error that xatlas itself raises becomes one. Any other exception is a bug and stops the run as before. The UVs come back through the pipe, 24 MB on the church, so a full disk is not taken for a failure of xatlas.

### 6. Baking the positions in tiles

One bake at 8192 px peaked at 14.5 GB in Blender, on the GPU and on the processor. That does not fit next to anything else. The image is therefore baked in tiles of at most 4096 px: for each tile the UVs are scaled and moved so that it covers 0 to 1, and Blender ignores what lies outside.

| 8192 px in tiles of | Peak | Time, GPU |
| --- | --- | --- |
| 8192 | 14.5 GB | 22 s |
| **4096** | **5.9 GB** | **20 s** |
| 2048 | 3.3 GB | 33 s |

Sizes that are no multiple of 4096 leave a part of the last tiles unused. Tried with 5000 px.

- **What is baked:** an emission shader with the position, one sample, no margin, colour space `Non-Color`. Positions are the mesh's own, negative ones included. A pixel no triangle covers is exactly (0, 0, 0). Blender sets the alpha to 1 everywhere, so it does not tell. If a real place falls exactly on (0, 0, 0), its pixel gets the colour of its neighbour, which nobody can see.
- **It is right:** compared with rays cast at the flat triangles in Open3D, the positions differ by 0.02 mm at the median and 0.13 mm at 99.99 %. Coverage differs on 5,746 of 45 million pixels, at edges.
- **Device:** CUDA when Blender finds a device. If a bake on it fails, the script bakes that tile and the rest on the processor. With `CUDA_VISIBLE_DEVICES` empty no device is found and the processor is used.
- **Check:** the pixels covered must be at least 95 % of the area of the triangles in the UVs. On the church the two agree to three digits, from 512 to 16384 px. This catches an empty or black image at its source.

### 7. Colouring

1. Read the colour cloud, keep positions in single precision and colours in 8 bits, and drop the rest at once: 3.9 GB for a moment, 0.7 GB after.
2. For 256 rows at a time, find the nearest point of each covered pixel with `Nearest`.
3. **Triangles too small for a pixel:** when the pixel under a triangle's middle is still empty, it gets the colour nearest to that middle. On the church 321 of 58,540 patches cover no pixel at 8192 px, and 36,000 at 1024 px. Without this they would show the colour of a neighbouring patch.
4. **Spread** eight pixels outward, from the pixels added last each time, not by moving the whole image. Then fill what is left with the average colour.
5. Turn the rows round, since an image starts at the top and V at the bottom, and write the PNG with Open3D. Its writer reported success for a small image on a full disk, so the file must also end with the PNG's end mark.
6. **The OBJ:** positions and UVs with nine digits, which gives back single precision exactly. UVs that are equal are written once. Triangles that were left out in decision 3 get, for all three corners, the UV of the middle of the nearest triangle that has one.

### 8. Sizes from 512 to 16384

| Church | 512 | 1024 | 2048 | 4096 | 8192 | 16384 |
| --- | --- | --- | --- | --- | --- | --- |
| Filled | 6 % | 16 % | 33 % | 53 % | 67 % | 73 % |
| xatlas came out at | 1994 | 2342 | 3161 | 4954 | 8697 | 16609 |

Below 512 px the space between patches goes below one pixel on the church. Above 16384 px many graphics cards do not show an image. 16384 px on the church: 37 s for xatlas, 72 s for the bake at 9.2 GB, 100 s for the colouring at 11 GB, a PNG of 197 MB. Of these peaks 4 to 5 GB are pages of the position map, which held four numbers per pixel in the trial and holds three in the code. No size in this range needs a check of the memory: the parts that grow with the image are read and written in pieces, except the image itself with 0.8 GB.

### 9. Blender ends with the command

Tried with today's `run_script`: Ctrl-C ends Blender within 0.3 s, but when the command is killed, Blender runs on. So `run_script` passes a `--python-expr` before the script. It asks the kernel to be killed with the parent (`prctl`, as in `workers.py`), sets `oom_score_adj` to 1000 and ends Blender if the parent has already changed. Tried: gone after 0.3 s. `preexec_fn` would do the same earlier, but Python warns against it in a process with threads, and NumPy has some.

Starting happens under `interrupts.held()`, and a `finally` kills Blender and waits for it. Exit by SIGKILL becomes the message about memory that `workers.py` uses. A limit that is exceeded becomes a `BlenderError`.

### 10. What is printed

```
Running texturing
Unwrapping the surface
Finding the place of every pixel
Colouring the pixels
The colour image has 8,192 x 8,192 pixels. One pixel covers about 0.0106 m.
```

The last number is the median over the surface. When xatlas fails, one more line follows "Unwrapping the surface", with the reason:

```
xatlas did not finish within 299 s. Blender unwraps the surface instead, so the texture is less sharp.
```

### 11. The dependency

`xatlas` 0.0.11 has a manylinux wheel for Python 3.13. It links against libstdc++, libgcc and glibc only. Both development shells provide these for Open3D already, and it unwrapped shapes in `.#ci` as well as in the default shell. It has no type information; pyright accepts it without a message.

### 12. Proof

| Check | Where | Independent because |
| --- | --- | --- |
| Rectangle with four colours: each corner has its colour at its place | CI with rays for the bake, and with Blender | Blender's importer reads the files |
| Colour of every covered pixel against the nearest point | CI | places come from rays at the OBJ's UVs, distances from comparing all pairs |
| Blending at two million places never meets another patch | CI on small shapes, by hand on the church | patches are found from the OBJ, not from xatlas |
| Scale 0.001, 1 and 100, triangles without area, a street, two triangles | CI | shapes are made in the test |
| Hang, crash and unusable result of xatlas | CI for the choice, Blender for the result | real processes |
| Ctrl-C, killed command, killed child in each step | CI and Blender | real processes and signals |
| The bake against rays | Blender, and with a GPU | another program |
| The church: time, memory, filled share, size of a pixel, colours, seams | by hand | from the finished files |
| Pictures of the church and of the rectangle | by hand | a person looks |

`tests/check_sample_scan.py` limits: 250 s and 10 GB for texturing, 64 % filled, 1.1 cm per pixel at the median, 99.9 % of 1 million covered pixels with exactly the colour of their nearest point, no blending across patches.

### 13. Entries for the rules

`design-texturing.md` is the record of why things are as they are. A task adds one dated entry with:

- The mesh is scaled before unwrapping, and why.
- No patch is larger than 1/64 of the surface, with the numbers of the street.
- Triangles without area get the place of a neighbour. Blender hangs on some of them.
- Blocks of at most 62,500 triangles, and the time limit with its measurements.
- The fallback's margin gets smaller when it does not fit.
- One bake needs 14.5 GB, so it is done in tiles.
- The GPU does not make the bake faster: 20 s against 17 s.
- The image can be 512 to 16384 px, with the table of decision 8.
- A patch without a pixel of its own gets one where possible.
- The alternative without Blender, with its numbers (below), and what was decided about it.
- For export: Open3D's image writer can report success on a full disk.
- What the finished stage measured on the church.

## Alternatives

**Rays instead of the bake.** Lay the triangles flat at their UVs and cast one ray per pixel with Open3D. It gives the triangle and the place in it, and from these the position. On the church it took 3 s where Blender takes 17 to 20 s, needed 2.3 GB instead of 5.9 GB, and gave the same positions to 0.02 mm. It needs no GPU, no tiles, no check of empty pixels and no file of 0.8 GB, and it would run in CI. Blender would remain for the fallback only.

It is not taken here, because decision 1 of the map gives the bake to Blender and the user settled it. A change of that belongs to the map. The step has one place in the code, so it could be exchanged later without touching the others. The tests use these rays as the independent check.

**Refusing large images instead of tiles.** 8192 px is the default, and one bake of it does not fit in 15 GB.

## Risks / Trade-offs

- [xatlas has one maintainer and its last version is 0.0.11] → The version is locked, the fallback does not need it, and its result is checked.
- [A smooth, flat strip becomes one patch in spite of the limit on patches, since xatlas does not split a plane] → Scans are rough. A street whose corners are moved by a tenth of the distance between them is split.
- [On the fallback a street uses little of the image] → Accepted, the run says that the texture is less sharp.
- [A GPU that fails was not provoked in the trial] → The test replaces the device by one that raises. The coverage check stands behind it.
- [The bake needs about 4.5 GB for a tile, whatever the image size from 4096 px on] → Meshing needs more on any scan of more than 8 million points. If it does not fit, the message says so.
- [CI cannot run the real bake] → The stage runs in CI with rays in its place, and the local gates run the real one.
