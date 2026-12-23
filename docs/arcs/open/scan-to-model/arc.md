status: filling
opened: 2026-12-22
map: map.md
amendments: 5

# Scan to model

One command that turns a LiDAR scan (PLY) into a textured model that opens in an ordinary viewer (GLB, FBX, OBJ). The structure is in [map.md](map.md); merging the pull request that adds it ratifies it.

## Progress

- [x] Map
- [x] Skeleton: the command, the shared shapes and the stage boundaries, with stages that do nothing yet
- [x] Ingest: any PLY scan to the working cloud and the colour cloud
- [x] Meshing: the working cloud to a mesh of about 1 million triangles
- [x] Texturing: the mesh gets a colour image of 8192 px from the colour cloud
- [x] Export: the finished model as GLB, FBX or OBJ

Next step: every stage is built. Whether the arc closes, or stays open for the known problems below, is for the user to decide.

## Where work stopped

2026-12-23, after `face-undersides` was built: undersides of objects now face down.

**Next, in the order the user confirmed:**

- **#27, a strip along the thin edge of a stone tool faces inward, together with #26, small flat boxes.** Both are in `src/lidar_to_3d/facing.py`. That they have the same cause is a guess. To see the strip: run `stone_tools/1.ply` with `--keep-work` and look at `mesh.ply` from above, near the tip.
- **#12, the crash.** The cause is unknown, probably a race between threads in Open3D. The issue names two ways out: one thread for small clouds, or one automatic retry.

After these comes closing the arc, which the user has not confirmed.

**Waits for the user:**

- How a GLB looks in the program they normally use. The viewers of Windows, macOS and telephones could not be tried here.
- Whether the arc closes after these.

**To try the command:** the scans are in `data/` of the main checkout, described in `data/README.md`. A GLB of the church and of the raccoon, and pictures, are in `out/` there. Git ignores both folders.

## What the user decided

2026-12-22:

- The result is for viewing: about 1 million triangles, with the fine detail in the texture. GLB first, OBJ and FBX as well.
- Trees, street and everything else in the scan stay. An option crops to a box. Removing vegetation automatically is out of scope.
- Surfaces the scanner never saw stay open, except gaps up to ten times the detail, which are closed. Loose pieces smaller than that are removed.
- About 1 million triangles is the default; an option sets another number.
- A scan without colours skips texturing and gives a grey model.
- The model's vertices are always near zero, and a transform moves it back to the scan's coordinates. An option leaves it at the origin and writes the offset to a file next to it. An OBJ has no transforms, so it always works like that.

2026-12-23:

- The limit for gaps and loose pieces is ten times the larger of the detail and the distance between the points.
- When the memory is too small for meshing, the run stops and names a `--detail` that should fit, if there is one.
- The colour image is 8192 px by default, with an option for another size. The finished model holds it as JPEG. Closed gaps take the colour of the nearest scanned points.
- xatlas unwraps the mesh, and Open3D finds the place of every pixel, which Blender was meant to bake. The methods that were compared, and why the others lost, are in [design-texturing.md](design-texturing.md).
- A point that is exactly black, 0, 0, 0, has no colour. It counts for the shape, and its place takes the colour of the nearest point that has one. A scan with only such points counts as one without colours.
- The viewer lights the model as it does by default; the file asks for nothing about light. A model far from zero keeps its transform, and the run warns about it. Surfaces are visible from both sides where the format can say so. OBJ has Y up. The reasons are in [design-export.md](design-export.md).

## Sample scan

Good Death's Church (`boa_morte`) from CHAS, https://doi.org/10.5281/zenodo.2609498, file `raw_boa_morte.7z`, md5 `f9e8446cdebd71555cf8b185b1a18764`. Licence CC BY 4.0: anything published from it credits Paiva, Cogima, Dezen-Kempter and Carvalho. It is kept in `data/boa_morte/raw/boa_morte.ply` in the main checkout, which git ignores, so a worktree reads it from there.

| Measured | Value |
| --- | --- |
| File | 6.76 GB, ASCII PLY, colours, no normals |
| Points | 177,481,850, no exact duplicates in 24 sampled boxes |
| Size | 73 x 73 x 30 along the axes, Z up, taken to be metres |
| Point spacing | median about 2 mm, up to 8 mm on sparse parts |
| Noise | about 1 mm from a local plane |
| Left after thinning | 30.5 million points at 1 cm, 12.7 million at 2 cm, 3.9 million at 5 cm |

## Trial of the whole chain

Throwaway scripts on 2026-12-22, 16 threads, 15 GB of memory, RTX 4080. They show that the structure works, not which settings are right.

| Step | Result | Time | Peak memory |
| --- | --- | --- | --- |
| Open3D reads the whole file | 177 million points | 56 s | 14.2 GB |
| Thin to 2 cm, estimate normals | 12.7 million points | 26 s | |
| Point the normals outward on a 10 cm copy, pass them on | correct on the facade, roofs and towers | 32 s | 3.9 GB |
| Poisson, depth 11 | 15.2 million triangles | 79 s | 7.9 GB |
| Cut surface more than 8 cm from a point | 12.9 million triangles | 6 s | 7.9 GB |
| Drop fragments, simplify | 1 million triangles, 12 mm off at the 95th percentile | 110 s | 9.6 GB |
| Unwrap and bake positions in Blender, 8192 px | 6 % of the image used | 22 s | |
| Colour each pixel from the 1 cm scan | sharp roof tiles and clock face | 34 s | 4.0 GB |
| Export GLB | 59 MB | 3 s | |

FBX, tried the same day with the 1 million triangle church at 500 km east, 4100 km north and 800 m up: Blender writes one file of 59 MB with the 8192 px image inside in 2 s (`path_mode='COPY'`, `embed_textures=True`, `apply_scale_options='FBX_SCALE_ALL'`). Both of Blender's importers read it back with the vertices near zero, the transform exact, positions within 0.01 mm, scale 1 and the image present. No program other than Blender was tried.

Known problems:

- **Texturing:** built. The sample scan takes 92 s and 3.6 GB, 67 % of the image is filled, and a pixel covers 1.06 cm. A real street and a raccoon figurine work too. The rules are in [design-texturing.md](design-texturing.md). Still open:
  - A flat strip without any roughness can stay one patch and leave much of the image empty.
  - When xatlas fails on a long scan, Blender's unwrapping leaves much of the image empty.
  - Points further apart than a pixel show as spots of one colour.
  - On the church, colours of neighbouring patches run together at 1024 px and below. The run says so.
- **Export:** built. The church takes 4 to 8 s and at most 1.5 GB in any format. The rules are in [design-export.md](design-export.md). Still open:
  - Some programs, Blender and Babylon.js among them, show a model far from zero broken. `--move-to-origin` is the answer, and the run says so.
  - Unity, Unreal, Maya, 3ds Max, SketchUp and the viewers of Windows, macOS and telephones were not tried.
  - FBX and OBJ cannot ask for both sides to be visible, so three.js hides the back of their surfaces.
- **Meshing:** built. The sample scan takes 222 s and 7.8 GB, and gives 994,780 triangles. The roof and the spires are closed, and 99.4 % of what is seen from above shows its front. The rules are in [design-meshing.md](design-meshing.md). Still open:
  - Thin crosses and wires break into pieces, and the smallest of them are removed.
  - Walls thinner than about 8 measures, 15 cm on the church, can show their back on one side. Along the thin edges of stone tools a strip does (#27).
  - Small flat boxes whose sides run along the axes of the scan can show their back on part of the underside (#26).
  - Ground hidden from above, under trees or a wide low roof, can face down in part. The user accepted this.
  - Parts of a scan more than about twice as sparse as the rest get holes or vanish. Ledges and cornices keep openings where the scanner saw little.
  - A scan made indoors may face the wrong way round.
- **Ingest:** solved. It reads the sample scan in pieces, in 28 s with the file in the system's cache and 40 s without, with 2.3 GB of memory for all its processes. 14.2 million points are left at 1.8 cm for the shape and 34.6 million at 0.9 cm for the colours. `tests/check_sample_scan.py` measures it again. The rules are in [design-ingest.md](design-ingest.md).
