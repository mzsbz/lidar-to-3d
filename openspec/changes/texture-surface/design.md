# Design

## Context

Region: texturing, plus what amendments 3 and 4 in `docs/arcs/open/scan-to-model/map.md` require in the spine. The rules are in `design-texturing.md` beside it, with the comparisons behind them, and are not repeated here. This document says how the code keeps them.

Measured on 2026-12-23 with throwaway scripts that do what is described below, 16 processors, 15 GB of memory, xatlas 0.0.11, Open3D 0.20, Blender 5.2.3. The church is the sample scan's mesh, 995,015 triangles on 5,041 m2, with its colour cloud of 34.6 million points. Memory is the highest value of the process during the step.

| Step on the church | 8192 px | 16384 px | Memory at 8192 px | At 16384 px |
| --- | --- | --- | --- | --- |
| xatlas, 16 blocks | 30 s | 36 s | 1.0 GB | 1.0 GB |
| Read the colour cloud | 5 s | 5 s | 3.9 GB | 3.9 GB |
| Build the search | 10 s | 10 s | 1.4 GB | 1.4 GB |
| Rays | 3 s | 12 s | 2.2 GB | 3.3 GB |
| Nearest colours | 5 s | 19 s | with the rays | with the rays |
| Colours for small triangles, average colour | 1 s | 3 s | 2.2 GB | 6.3 GB |
| Spread the colour | 9 s | 31 s | 1.4 GB | 2.8 GB |
| Write the PNG, 73 and 199 MB | 8 s | 25 s | 1.8 GB | 4.0 GB |
| Write the OBJ, 90 MB | 1 s | 1 s | 1.8 GB | 3.5 GB |
| **Together** | **72 s** | **143 s** | **3.9 GB** | **6.3 GB** |

Estimates, not measured: another 2 s for starting the two processes, and about 4 GB instead of 6.3 GB at 16384 px, because the code adds up the average colour in bands and the trial did it at once.

## Goals / Non-Goals

**Goals:**

- One path through the code for every mesh, from two triangles to several million, from millimetres to kilometres.
- Everything but the fallback runs in CI.

**Non-Goals:**

- The JPEG in the model, and whether a viewer shows both sides of the surface. Both are export's.
- A sharper image than the points allow. Where points are further apart than pixels, each point is a spot of one colour, as rule 3 of `design-texturing.md` says.

## Decisions

### 1. Modules and boundaries

| Module | Holds |
| --- | --- |
| `texturing.py` | `TexturedMesh`, `check_size`, `run`, which calls the steps, chooses the fallback and prints |
| `unwrapping.py` (new) | What both methods get, blocks, xatlas, the check of a result, the time limit |
| `places.py` (new) | `Places`: which place of the surface each pixel covers, for some rows at a time. The only place with rays |
| `colouring.py` (new) | From the places and the colour cloud to the image and the OBJ |
| `for_blender/unwrap.py` (new) | The fallback, a script that Blender runs. The only file here that imports `bpy`, and nothing in `src/` imports it |
| `workers.py` | Gains `alone_within`, which is `alone` with a time limit |
| `blender.py` | Gains the time limit, the end with the command, and the message about memory |
| `meshing.py` | `Mesh.read()`, see below |

| Function | Signature |
| --- | --- |
| `texturing.run` | `(mesh, colours, size, work) -> TexturedMesh` |
| `pipeline.run` | gains `texture_size=8192` after `triangles` |
| `Places` | made from `(vertices, triangles, uvs, size)`; `rows(first, count) -> (which pixels are covered, their positions)` |
| `run_script` | `(script, *args, seconds=None) -> str` |
| `Mesh.read` | `() -> (vertices in single precision, triangles)` |

`Mesh.read` is new in meshing's module. The file does not change, so no shape changes: it is the reader that both clouds already have, and export will use it for grey models. It reads the layout that `Mesh.write` writes with NumPy, checks that the file has exactly the size its header implies and that every index names a vertex, and names the file otherwise. Open3D's reader is not used, because it returns an empty or partly arbitrary mesh for a damaged file.

`nearest.py` now serves two stages. So do the two lines in `meshing.py` that keep Open3D from printing through Python, where `workers.alone` does not hide it. The trial showed such a remark at the end of the process. They become one shared function in the spine.

### 2. The steps, and what runs where

| Step | Runs in |
| --- | --- |
| Read the mesh, prepare it, xatlas, check the result | `workers.alone_within` |
| Only if that failed: Smart UV Project and Pack Islands | Blender, with the same limit |
| Places, colours, spreading, PNG, OBJ and MTL | `workers.alone` |

The command's own process only waits, so Ctrl-C works at any moment. xatlas and Open3D do not let Python react during a call. The rays are part of the last process, so Ctrl-C, a killed command, a killed process and memory running out are handled there by `workers.alone` as they are for meshing. Nothing new is needed for them.

What the steps hand to each other, the UVs and for the fallback the prepared mesh, lies in a folder of its own inside the working folder, made with `TemporaryDirectory`. It holds some tens of megabytes on the church and is gone after success, failure and Ctrl-C, also with `--keep-work`.

### 3. Unwrapping with xatlas

1. **Leave out triangles without area:** those that name a corner twice, and those below a five-millionth of the average area, a little above xatlas's own limit after scaling. xatlas gives them no patch, and Blender hangs on some (decision 4). When none is left, the stage stops with a message.
2. **Scale the mesh** around its middle so that the average triangle has the area 1. xatlas has fixed limits of about 1e-7 for areas. Generated meshes showed it: a ball of 1 mm radius got no UVs at all, and a rectangle of 2 by 3 mm an image of 26 pixels. Scaled, the rectangle came out the same at 0.00001, 0.001, 1 and 1000 times its size, and the ball was filled to 47 to 63 % at every size. On the church the triangles without a patch went from 1 to 0.
3. **Blocks:** halve the triangles along the longest side of their middles until no block has more than 62,500. The time grows faster than a block's size:

   | Triangles | 1 block | 2 | 4 | 8 |
   | --- | --- | --- | --- | --- |
   | 60,000 | 10.2 s | 4.9 s | 3.5 s | 2.9 s |
   | 125,000 | 21.9 s | 10.7 s | 9.3 s | 5.7 s |
   | 250,000 | 54.6 s | 21.7 s | 14.1 s | 10.3 s |

   The church gets 16 blocks. With 4, 8 and 32 it took 73, 46 and 30 s, all between 67 and 68 % filled.
4. **Options:** `resolution` the size asked for, `padding` 2, `bilinear` off, and `max_chart_area` 1/64 of the whole area. The last one is new. Without it a generated mesh of a rough street, 1000 by 10 m, became one patch and used 1 % of the image, with it 70 %. A generated point cloud of such a street, meshed by the command, went from 2.5 % to 53 to 57 % (decision 7). The church stays at 67.7 %, a ball gains, a box does not change.
5. **Scale the result** to the size asked for: UVs are divided by the longer side of what xatlas returned. Then keep them within 0 and 1.
6. **Check it:** one image, all numbers finite, and at least 99.9 % of the triangles handed in have a patch. Otherwise it counts as failed.

**The padding holds after scaling down.** xatlas leaves at least four empty pixels between patches at padding 2, and the atlas for 8192 came out at 8689 x 8697, so they shrink to 94 %. Counted on the church's final image, patches have at least four empty pixels between them, and at 512 px still one. Two million random places on the surface, read by blending four pixels, never touched a pixel of another patch, at 512, 1024, 2048, 4096, 8192 and 16384 px. Padding 1 also passed and would make a pixel cover 4 % less, but leaves nothing for the smaller copies of an image that viewers make. Padding 4 costs 12 % of the image.

When the scaling can leave less than two pixels between patches, below a half, the run goes on and says it. A viewer that blends four pixels reaches over a pixel beyond the edge of a patch, and a pixel has the colour of a patch that covers only its middle. The first rule was one pixel, but then the church at 512 px mixed colours at 11 % of the places without a remark. Now the remark appears on the church at 512 and 1024 px, and not at 2048 and 8192 px.

### 4. The fallback in Blender

The same prepared mesh, Smart UV Project at 66 degrees, islands scaled to the same density, then Pack Islands with exact shapes (`CONCAVE`), as in the comparison. 17 s and 1.8 GB on the church, 53 s and 5.8 GB on 4 million triangles.

- **It can hang.** With one triangle that names a corner twice, or whose corners lie in one place, Smart UV Project did not return within 9 minutes on a generated ball of 1,520 triangles. Without such triangles it took 2 s. Decision 3 leaves them out, and the call has a time limit all the same.
- **The margin can eat the image.** With 115,000 islands and a margin of 2 px at 1024 px, all islands shrank to nothing and UVs reached 1.9. So the script tries margins of 2, 1 and 0.5 px and takes the first that leaves all UVs within 0 and 1 and the islands with an area. Each patch has the margin around it, so two patches lie twice the margin apart: measured on generated shapes 3.7 to 4 px, 1.8 to 2 px and 0.9 to 1 px. At a margin of 1 px none of 2 million places blended in another patch, at 0.5 px up to 0.0003 % did. So the rule of two pixels gives the remark at 0.5 px only. The church needs 1 px at 1024 px and keeps 2 px at 2048 and 8192 px. If none works, the script fails. 20,000 separate triangles at 512 px need 1 px.
- **Few large patches make exact shapes slow.** Found while building: the 6 patches of a plain box took about two minutes, 3 boxes the same, 10 boxes 21 s and 30 boxes 7 s. Below 200 patches the script packs them as boxes, which takes no time. At the same image size of 512 px it filled as much: 54 % on a ball, 75 % against 74 % on 3 boxes, 78 % on 10 and 72 % on 30. On the church, with 115,000 patches at 8192 px, exact shapes take 10 s and fill 44 % against 38 %.

### 5. Time limits

**60 s plus 240 s for each million triangles**, for xatlas and for the fallback.

| Measured with xatlas | Time | Limit |
| --- | --- | --- |
| 2 to 10,000 triangles, 512 to 16384 px | up to 2.6 s | 60 to 62 s |
| Church, 4 or 16 processors | 29 to 32 s | 299 s |
| Church, 2 processors | 48 s | 299 s |
| Church, 1 processor | 90 s | 299 s |
| Church with every triangle cut into four, 4 million | 59 s | 1,015 s |
| Generated street from the command, 75,786 triangles | 3 s | 78 s |

So a machine three times slower with a single processor still finishes. A hang costs five minutes on the church and one minute on a small scan, after which the run goes on by itself.

The hang that users report did not appear in 600 runs on small random shapes under WSL. So a test puts a function that never returns in xatlas's place.

`workers.alone_within(seconds, function, ...)` waits on the pipe with a limit and then ends the process like Ctrl-C does. It raises `TookTooLongError`, a `LidarTo3dError`. Every `LidarTo3dError` from this step leads to the fallback: a hang, a crash, no memory, an unusable result. An error that xatlas itself raises becomes one. Any other exception is a bug and stops the run as before. The UVs come back through the pipe, 24 MB on the church, and the command writes them for the next step, so a full disk is not taken for a failure of xatlas.

### 6. The places of the pixels

`Places` lays the triangles flat at their UVs, in pixels, and casts one ray down at the middle of each pixel, with Open3D on the processor. A hit gives the triangle and the place in it, and the triangle's corners give the position on the surface.

**The position map never exists as a whole.** A band of 256 rows is cast and coloured at once, then the next. That is simpler than a map: no array or file of 0.8 GB, or 3.2 GB at 16384 px, no sign for empty pixels, nothing to clean up, and no full disk to handle in this step. Nothing needs the positions twice. A band at 16384 px is 4.2 million rays.

**It is right.** Compared on the church with positions worked out in double precision from the UVs, for 64,000 places at 8192 px, they are off by 0.001 mm at the median and 0.005 mm at most. The share of covered pixels is the same as the area of the triangles in the UVs, 67.72 %. On a ball at 1 and 0.001 times its size, at 512 and 700 px, a plain rasteriser in NumPy covers exactly the same pixels, and positions differ by less than a millionth of the radius. Blender's bake, compared before it was dropped, differs from the rays by 0.02 mm at the median.

**No GPU.** Open3D casts these rays on the processor, and 3 s leave nothing to gain. So nothing in the product uses CUDA now. The project's support for it stays as it is: Open3D's CUDA build, Blender with its CUDA kernels in `nix/blender.nix`, and both tests in `tests/test_gpu.py`, which check that Open3D computes and Blender bakes on the GPU. The requirements on GPU tests in `infra-ci-workflows` stay valid, and no new test needs the marker `gpu`.

### 7. Colouring

1. Read the colour cloud, keep positions in single precision and colours in 8 bits, and drop the rest at once: 3.9 GB for a moment, 0.7 GB after.
2. For each band, find the nearest point of each covered pixel with `Nearest`, and add to the sum of the colours.
3. **Triangles too small for a pixel:** when the pixel under a triangle's middle is still empty, it gets the colour nearest to that middle. On the church 321 of 58,540 patches cover no pixel at 8192 px, and 36,000 at 1024 px. Without this they would show the colour of a neighbouring patch. It also means that at least one pixel always has a colour. Found while building: the middle alone is not enough. A triangle of 231 by 7.5 mm was a patch of its own, 20 pixels long and half a pixel wide, and the neighbour's green spread over most of it. So triangles lower than 2.2 pixels are walked from end to end, and every empty pixel on the way gets the colour of its place. Before, 9 patches of the church and 112 with the fallback showed another patch's colour somewhere. Now it is 1, and 10 with the fallback. Why these are left was not looked into.
4. **Spread** eight pixels outward, from the pixels added last each time, not by moving the whole image. Then fill what is left with the average colour.
5. Turn the rows round, since an image starts at the top and V at the bottom, and write the PNG with Open3D. Its writer reported success for a small image on a full disk, so the file must also end with the PNG's end mark.
6. **The OBJ:** positions and UVs with nine digits, which gives back single precision exactly. UVs that are equal are written once. Triangles that were left out in decision 3 get, for all three corners, the UV of the middle of the nearest triangle that has one.

**Tried on generated point clouds,** with ingest and meshing as they are on main and the trial's unwrapping and colouring after them. Neither stage refused them.

| | Street | Small object |
| --- | --- | --- |
| Point cloud | 1000 by 10 m, 1.9 m high with kerbs and parked boxes, 4.1 million points | a dented ball 6 mm wide, 45,000 points 0.05 mm apart |
| Mesh | 75,786 triangles, 10,500 m2, no gap or piece removed | 30,112 triangles, 0.001 mm off the true shape at the median, 99.99 % face outward |
| Filled at 8192 px, without scaling or limit on patches | 2.4 %, 69 s | nothing, no triangle got UVs |
| Filled as planned | 57 %, 3 s | 52 %, 2 s |
| One pixel covers | 1.65 cm | 0.0019 mm |
| Triangles without a patch, given a neighbour's place | 0 | 5 |
| Middles of triangles with the expected colour, away from the borders of colours | all | 99.996 % |

With a quarter of the points, three runs filled 53 to 56 % of the image at 8192 px and 51 to 52 % at 2048 px. Meshing gives slightly different triangles each time, so a test must leave room.

### 8. Sizes from 512 to 16384

| Church | 512 | 1024 | 2048 | 4096 | 8192 | 16384 |
| --- | --- | --- | --- | --- | --- | --- |
| Filled | 6 % | 16 % | 33 % | 53 % | 68 % | 74 % |
| xatlas came out at | 1994 | 2342 | 3161 | 4954 | 8673 | 16526 |

The first four columns were measured without the limit on patches, which hardly changes the church. Below 512 px the space between patches goes below one pixel on the church. Above 16384 px many graphics cards do not show an image. No size in this range needs a check of the memory: the rays and the search work in bands, and only the image itself grows, to 0.8 GB, with a second copy while its rows are turned.

### 9. What `blender.py` still needs

Blender now runs only when xatlas has failed. Each of the three additions was looked at again:

| Addition | Kept, because |
| --- | --- |
| Time limit | Blender's unwrapping did hang. The triangles that caused it are left out, but nobody knows whether they are the only cause, and a fallback that hangs would never end the run |
| Ends with the command | The fallback runs for 17 s on the church and up to its limit when it hangs. A killed command would leave it running. Export will need it too |
| Message about memory | The fallback took 5.8 GB on 4 million triangles. Today the user would read "exit code -9". It is the text that `workers.py` already has |

Tried with today's `run_script`: Ctrl-C ends Blender within 0.3 s, but when the command is killed, Blender runs on. So `run_script` passes a `--python-expr` before the script. It asks the kernel to be killed with the parent (`prctl`, as in `workers.py`), sets `oom_score_adj` to 1000 so that the system ends Blender and no other program, and ends Blender if the parent has already changed. Tried: gone after 0.3 s. `preexec_fn` would do the same earlier, but Python warns against it in a process with threads, and NumPy has some.

Starting happens under `interrupts.held()`, and a `finally` kills Blender and waits for it. Exit by SIGKILL becomes the message about memory. A limit that is exceeded becomes a `BlenderError`.

### 10. What is printed

```
Running texturing
Unwrapping the surface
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

The rays are the product now, so they cannot check themselves. `tests/flat.py` is a plain rasteriser in NumPy that knows nothing of Open3D: for each triangle it solves for the pixels in its box, in double precision. 1,520 triangles at 700 px take it 0.1 s.

| Check | Where | Independent because |
| --- | --- | --- |
| Places of the pixels of two triangles | CI | worked out by hand |
| Places on a ball, a box and a rough floor, small, large and with negative coordinates | CI | the rasteriser in `tests/flat.py` |
| Places on a ball against a real bake | Blender, one test | another program |
| Rectangle with four colours: each quarter has its colour at its place | CI with Open3D's reader, and with Blender's importer | other programs read the files |
| Colour of every covered pixel against the nearest point | CI | the rasteriser gives the places, comparing all pairs the distances |
| Blending of pixels never meets another patch | CI on small shapes, by hand on the church | patches are found from the OBJ, not from xatlas |
| Scale 0.001, 1 and 100, triangles without area, two triangles | CI | generated meshes |
| A street and an object of a few millimetres through the installed command | CI | generated point clouds whose colours tell the place |
| Hang, crash and unusable result of xatlas | CI for the choice, Blender for the result | real processes |
| Ctrl-C, killed command, killed child in each step | CI, for the fallback with Blender | real processes and signals |
| The church: time, memory, filled share, size of a pixel, colours, seams | by hand | from the finished files |
| Pictures of the church, the street and the small object | by hand | a person looks |

`tests/check_sample_scan.py` limits: 200 s and 6 GB for texturing, 64 % filled, 1.1 cm per pixel at the median, and no blending across patches. For 1 million places chosen on the surface, the position of the middle of the pixel they fall on is worked out from the OBJ in double precision, and 99.9 % of the pixels have exactly the colour of the nearest point.

### 13. Entries for the rules

`design-texturing.md` is the record of why things are as they are. It already holds the choice of xatlas, when to look at it again, and the comparison of rays and bake. A task adds one dated entry with what is still missing:

- The mesh is scaled before unwrapping, and why.
- No patch is larger than 1/64 of the surface, with the numbers of the street.
- What was tried on shapes was tried on generated meshes and generated point clouds, not on real scans. The only real scan is the church.
- Triangles without area get the place of a neighbour. Blender hangs on some of them.
- Blocks of at most 62,500 triangles, and the time limit with its measurements.
- The fallback's margin gets smaller when it does not fit.
- How exact the rays are, and that they are cast in bands, so no position map exists as a whole.
- The image can be 512 to 16384 px, with the table of decision 8.
- A patch without a pixel of its own gets one where possible.
- For export: Open3D's image writer can report success on a full disk.
- What the finished stage measured on the church, the street and the small object.
- Points that are exactly black have no colour, with the numbers of the real street.

### 14. Points without a colour

Decided by the user on 2026-12-23, after a real street showed them: **a point that is exactly 0, 0, 0 in the scan has no colour.** In that scan 4.7 % of the points are like that, and none has a brightest channel from 1 to 9, so black there means that no camera saw the point. With the rule of the nearest point they would show as black dots and streaks.

- **Ingest leaves them out of the colour cloud.** Texturing then needs no rule of its own: a pixel takes the nearest point that has a colour, and no colour cloud already means a scan without colours. The definition of the colour cloud's file does not change.
- **They count for the shape.** The working cloud is made from all points, as before.
- **In a cube of the colour cloud that holds both kinds, only the points with a colour are averaged,** position and colour alike. So black neither wins nor darkens the average.
- **The rule looks at the scan's own numbers,** before 16 bits become 8. The 16-bit colour 1 0 0 is a colour. Colours in floating point are refused by ingest today, so the rule does not meet them.
- **When every point used is black, the scan counts as one without colours.** This is known after the first pass over the scan, so nothing is written that has to be removed.
- **The run says how many there are** from one point in a thousand on. On the church it is about one in a million, and a line about it would only raise questions.
- **Accepted:** a place that really is pure black takes its neighbour's colour.

In the files between ingest's two steps, the sums of a fine cube get a mark for whether its points have a colour. A cube with both kinds has two rows. That costs memory only where both kinds meet, instead of four more sums for every cube.

## Alternatives

**Texturing ignores black points of the colour cloud.** Too late: by then black and coloured points of a cube are averaged.

**Blender bakes the position map.** The first version of this plan. Dropped by the user on 2026-12-23. The numbers are in `design-texturing.md`.

**One position map for the whole image.** Slightly shorter, since the bands fall away, but 0.8 GB more at 8192 px and 3.2 GB more at 16384 px.

**Our own rasteriser in the product.** Written with loops as in `tests/flat.py`, it would take minutes on a million triangles. Rays need a few lines and 3 s.

## Risks / Trade-offs

- [xatlas has one maintainer and its last version is 0.0.11] → The version is locked, the fallback does not need it, and its result is checked.
- [A smooth, flat strip becomes one patch in spite of the limit on patches, since xatlas does not split a plane] → Scans are rough. A generated street whose corners are moved by a tenth of the distance between them is split, and so is the one from the command.
- [The shapes at the ends of the range are generated, and real scans of a street or a small object may behave otherwise] → The rules do not depend on them, the fallback stands behind xatlas, and the record says so.
- [On the fallback a street uses little of the image] → Accepted, the run says that the texture is less sharp.
- [The fallback runs rarely, so nobody notices when it breaks] → Tests marked `blender` run it in the local gates on every push.
- [An update of Open3D changes what a ray at an edge hits] → The version is locked, and the rasteriser in the tests would show it.
