# Design: texturing

The rules of the third stage: from the mesh and the colour cloud to the textured mesh. Settled with the user on 2026-12-23, after a trial on the sample scan and a comparison of unwrapping methods. How the code does it belongs to the change that builds it.

## What a user meets

1. **The colour image is 8192 x 8192 pixels.** `--texture-size PIXELS` sets another size.
2. **Every part of the surface gets the same sharpness,** as far as unwrapping allows: about 1.06 cm per pixel on the church, whose colour points are 0.9 cm apart.
3. **A pixel takes the colour of the nearest scanned point.** Surface that closes a small gap has no points of its own and is coloured the same way, not grey.
4. **The colour reaches past the edge of every patch,** so that no seams show.
5. **The finished model holds the image as JPEG at quality 90.** The image in the working folder is a PNG, so nothing is lost before export. Writing the JPEG is export's work.

## How the surface is laid out

- **xatlas unwraps the mesh, in blocks.** The mesh is split into blocks of neighbouring triangles, xatlas cuts each into patches, and all patches go into one image.
- **It runs in a process of its own, with a time limit.** When it hangs or fails, Blender's Smart UV Project and Pack Islands do the unwrapping, and the run says that the texture is less sharp.
- **Open3D finds the position map,** by casting one ray per pixel at the triangles laid flat, and Python colours the pixels. Blender was meant to bake it; see "Why rays instead of Blender's bake".

## Why xatlas in blocks

All methods ran on the church: 995,015 triangles, about 5,040 m2, an image of 8192 px, 16 threads. "One pixel covers" is the median over the surface. "Filled" is the share of the image that the triangles cover.

| Method | Filled | One pixel covers | Patches | Time |
| --- | --- | --- | --- | --- |
| Blender: Smart UV Project, then Pack Islands with exact shapes | 44 % | 1.30 cm | 115,063 | 18 s |
| Blender: the same, packed as boxes | 38 % | 1.40 cm | 115,063 | 10 s |
| Own patches of triangles that face alike (up to 75 degrees), packed by Blender | 53 % | 1.17 cm | 50,026 | about 16 s |
| The same patches with an own packer | 63 % | 1.08 cm | 50,026 | about 113 s |
| **xatlas in 16 blocks** | **68 %** | **1.06 cm** | **58,196** | **32 s, 0.85 GB** |
| xatlas in 64 blocks | 68 % | 1.06 cm | 58,656 | 28 s, 0.80 GB |
| xatlas on the whole mesh | | | | not finished, stopped after 260 s |
| Microsoft UVAtlas through Open3D, 64 partitions | | | | not finished, stopped after 260 s |

- **Overlap:** with xatlas in 16 blocks, 0.001 % of the covered pixels belong to more than one triangle. With Blender alone it is 0.026 %.
- **On a part of 100,000 triangles,** xatlas and the own patches with Blender's packer were equal at 67 %, and Blender alone reached 56 %. The lead of xatlas on the whole church over the own patches comes with the size of the mesh.
- **Own code was not worth it.** It comes close to xatlas only with a packer of our own, which is slower and would have to be maintained here.
- **The first trial's 6 %** was measured with other settings and another mesh. What exactly made it so low was not looked into. The best that Blender reached here is the 44 % above.
- **Mirrored patches:** xatlas mirrors about half of the triangles in the image. That does not matter for colours. It would matter for a normal map.

### Ruled out from reading, not tried

| Tool | Reason | Source |
| --- | --- | --- |
| PartUV (2025) | Far fewer patches in its paper, but it needs a neural network, and a part of its code is licensed for non-commercial use only. No report on a mesh of 1 million triangles was found | [paper](https://arxiv.org/abs/2511.16659), [licence](https://github.com/EricWang12/PartUV/blob/main/LICENSE) |
| CuMesh | Groups triangles on the GPU, then hands them to xatlas. Needs CUDA, which the map does not allow as a requirement | [code](https://github.com/JeffreyXiang/CuMesh) |
| texture-defrag (2021) | Improves a model that already has a texture; cannot unwrap a bare mesh. GPL-3.0, no Python package | [code](https://github.com/maggio-a/texture-defrag) |
| UVAtlas on its own | Archived in April 2026, and its page advises against using it in new projects. Has problems with meshes that are not manifold, which ours is not | [code](https://github.com/microsoft/UVAtlas), [wiki](https://github.com/microsoft/UVAtlas/wiki/UVAtlas) |

Two research methods came up in the search and were set aside from their summaries alone: [MeshQuery](https://arxiv.org/abs/2610.02507), which plans seams on clean quad meshes, and [ArtUV](https://arxiv.org/abs/2509.20710), which imitates the layouts artists make. Neither aims at noisy scans.

### When to look again

- **PartUV:** when all of it may be used commercially, and someone shows it on a noisy mesh of about 1 million triangles. Its strength, few patches, matters when people edit the texture by hand, which is not the goal here.
- **xatlas:** when it hangs in real use, or when the fallback runs more than rarely.

### What is known against xatlas

- **Slow on large meshes.** Users report hours at 1 to 5 million triangles ([36](https://github.com/jpcy/xatlas/issues/36), [103](https://github.com/jpcy/xatlas/issues/103)). Hence the blocks.
- **Hangs.** Two people report that the Python package never finished on a small model, one of them under WSL ([16](https://github.com/mworchel/xatlas-python/issues/16)). It did not happen in the trial, which ran under WSL. Hence the time limit and the fallback.

Its licence is MIT, and the Python package has a wheel for Python 3.13 on Linux.

## Why rays instead of Blender's bake

Decided by the user on 2026-12-23, after planning measured both on the church at 8192 px:

| Method | Time | Peak memory |
| --- | --- | --- |
| Blender on the GPU, in four tiles | 20 s | 5.9 GB |
| Blender on the processor, in four tiles | 17 s | 5.8 GB |
| Blender in one go | 22 s | 14.5 GB |
| **Rays with Open3D, on the processor** | **3 s** | **2.3 GB** |

The positions differ by 0.02 mm at the median and 0.13 mm at 99.99 %. Which pixels are covered differs on 5,746 of 45 million, at edges. Rays need no GPU, no tiles and no temporary file of 0.8 GB, and CI can test them, which it cannot do with Blender. Blender remains for the fallback of unwrapping.

## Trial of the colours

xatlas in 16 blocks, the positions baked in Blender on the GPU, 34.6 million colour points.

| Measured | Value |
| --- | --- |
| Baking the positions, with loading and saving | 26 s |
| Colouring 45.3 million pixels, with writing the test images | 41 s, 6.0 GB |
| From a pixel to its colour point | median 1.0 cm, 95 % within 2.8 cm, all within 9.8 cm |

| Image | Size | Mean difference per channel, of 255 |
| --- | --- | --- |
| PNG | 77 MB | none |
| JPEG 95 | 37 MB | 1.9 |
| **JPEG 90** | **26 MB** | **2.7** |
| JPEG 80 | 18 MB | 3.9 |

Seen in the pictures: roof tiles and the clock face are sharp, no seams show, and PNG and JPEG 90 look the same in a close-up of the roof. Blue and white specks in the trees are probably in the scan's own colours. That was not checked.

A larger image was not tried. The colour points are 0.9 cm apart, so it could add little on the church.

## Left to other sittings

- **Export:** writing the JPEG into each format, and whether a viewer shows both sides of the surface.

## Entries

The church is the sample scan. The street in Talamone and the raccoon figurine are real scans too: "Mobile laser scan of Talamone", scan 021, by Cmielewski, Legut-Pintal and Pintal ([source](https://zenodo.org/records/16603801)), and the scan by afinia3dprint ([source](https://zenodo.org/records/10341727)), both CC BY 4.0. "Generated" means made by a formula: as a mesh, or as a point cloud that went through the whole command.

- **2026-12-23, built.** Building texturing, and planning it, showed what the rules above did not say.
  - **The mesh is scaled before unwrapping,** so that the average triangle has the area 1. xatlas has fixed limits of about 1e-7 for areas. A generated mesh of a ball of 1 mm radius got no UVs at all without it.
  - **No patch is larger than 1/64 of the surface.** Otherwise a smooth, long surface becomes one strip and leaves the image empty. A generated mesh of a street, 1000 by 10 m, used 1 % of the image without the limit and 70 % with it, a generated point cloud of such a street 2.5 % and 53 to 57 % (plan's trial). The finished command fills 52 to 54 % at 2048 px. The church does not change.
  - **Triangles without area** are left out of the unwrapping, because Blender hangs on some of them and xatlas gives them no patch. They stay in the mesh and get the place of the nearest triangle that has one.
  - **Blocks have at most 62,500 triangles,** 16 on the church. More, smaller blocks save nothing there (plan's trial).
  - **The time limit** is 60 s and another 240 s for each million triangles, for xatlas and for the fallback. On the church xatlas and the preparation together took 44 s, 15 % of the limit. In the plan's trial it took 90 s with a single processor.
  - **The fallback's margin** starts at 2 px around each patch, so 4 px between two, and becomes 1 or 0.5 px when that does not fit. Below 200 patches Blender packs them as boxes: with exact shapes it needed two minutes for the 6 patches of a generated box and filled no more. On the church the fallback fills 44 %, a pixel covers 1.29 cm, and texturing takes 66 s and 3.8 GB
  - **The rays are exact** to 0.005 mm at most on the church (plan's trial). They are cast in bands of 256 rows and each band is coloured at once, so no position map ever exists as a whole.
  - **The image can have 512 to 16384 px.** Below 512 px patches of the church would lie less than a pixel apart, above 16384 px many graphics cards show nothing. How much of the church's image is filled (plan's trial):

    | 512 | 1024 | 2048 | 4096 | 8192 | 16384 |
    | --- | --- | --- | --- | --- | --- |
    | 6 % | 16 % | 33 % | 53 % | 68 % | 74 % |

  - **A patch without a pixel of its own** gets the pixels it lies on, unless another patch covers them. That goes for its whole length: a triangle of 231 by 7.5 mm, half a pixel wide, first showed the colour of its neighbour as a thin line.
  - **Small images mix colours, and the run says so** when patches can lie less than two pixels apart, because a viewer blends four pixels. On the church, of 4 million places read by blending four pixels, 11 % got some colour of another patch at 512 px, 0.3 % at 1024 px, 0.001 % at 2048 px and practically none at 8192 px. The remark appears at 512 and 1024 px, and not at 2048 and 8192 px. The first limit, one pixel, gave no remark at any of these sizes. In the fallback it appears only with the smallest margin, 0.5 px around each patch.
  - **Points that are exactly black have no colour. Decided by the user:** 5.07 million of the street's 108.5 million points, 4.7 %, are black, and none has a brightest channel from 1 to 9, so no camera saw them. They count for the shape only. The rule is in [design-ingest.md](design-ingest.md).
  - **For export:** Open3D's image writer can report success on a full disk when the image is small. Texturing checks that the PNG has its end mark.
  - **Points further apart than a pixel show as spots of one colour.** On the church they are 0.9 cm apart and a pixel covers 1.06 cm, so this shows only from very close by.
  - **Measured with the finished command,** 16 threads, 8192 px unless it says otherwise, memory of all processes of texturing together:

    | Real scan | Triangles | One pixel covers | Time | Peak memory |
    | --- | --- | --- | --- | --- |
    | Church | 994,996 | 1.06 cm | 92 s | 3.6 GB |
    | Church, 512 px | 995,000 | 59.9 cm | 59 s | 4.3 GB |
    | Church, 16384 px | 995,015 | 0.51 cm | 165 s | 4.0 GB |
    | Church, `--triangles 100` | 3,711 | 1.05 cm | 48 s | 3.8 GB |
    | Church, `--triangles 3000000` | 2,998,121 | 1.08 cm | 172 s | 4.1 GB |
    | One tower of the church, cropped | 744,354 | 0.13 cm | 50 s | 1.3 GB |
    | Street in Talamone, 367 m long | 999,872 | 2.04 cm | 62 s | 1.8 GB |
    | Raccoon, 15 cm high | 306,329 | 0.033 mm | 29 s | 1.2 GB |

    The rows for 512 px, 100 and 3,000,000 triangles were measured before the last change to the colouring of narrow patches.

    On the church 67.3 % of the image is filled. Of 989,250 pixels under random places, 99.996 % have exactly the colour of the nearest point, and at none of a million places does a viewer blend in another patch. `tests/check_sample_scan.py` measures it again. On the generated street and a generated object of 6 mm, 50 to 54 % of the image is filled at 2048 px, and the middle of every triangle away from the borders of colours has the colour of the formula.
  - **Looked at in Blender:** the church, the street and the raccoon show no seams, and no black or misplaced areas. White and green fringes on the street's roofs and trees, and blue leaves on the church's trees, are in the colours of the scans. This was checked against pictures that take the nearest point for every pixel of the screen, without unwrapping or image.
