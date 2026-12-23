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
