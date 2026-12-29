# lidar-to-3d

Turns a LiDAR scan (a PLY point cloud) into a textured 3D model that opens in an ordinary viewer.

The command reads a scan of any size, builds a surface of about 1 million triangles from it, puts the scan's colours on it as an image, and writes the model as GLB, FBX or OBJ. A scan without colours gives a plain grey model.

Each release is published on the [releases page](https://github.com/mzsbz/lidar-to-3d/releases), with what is new and what the known problems are.

## Running it

It needs Linux on x86-64 and [Nix](https://nixos.org/download/) with flakes. Nix brings everything else, Blender included.

```sh
sh scripts/project.sh setup
nix develop --command uv run lidar-to-3d scan.ply -o model.glb
```

The extension of the output chooses the format:

| | `.glb` | `.fbx` | `.obj` |
| --- | --- | --- | --- |
| Files | one | one | `model.obj`, `model.mtl`, `model.jpg` and `model.offset.json` |
| Where the model stands | at the scan's coordinates | at the scan's coordinates | near zero |
| Seen from behind | visible | depends on the program | depends on the program |
| Needs Blender | no | yes | no |

- **GLB** is the one to start with.
- **An OBJ belongs together with its other files.** Without the `.mtl` and the `.jpg` next to it, it has no colours. A grey one has no `.jpg`.
- **The model has Y up**, as most viewers expect. The file holds no lights: the viewer lights the model as it does by default, on top of the light and shadow that are in the scan's colours.
- **If the model looks jagged, or nothing shows**, the scan may lie far from zero, as surveys do. Some programs, Blender among them, cannot show a model there properly. Run the command again with `--move-to-origin`: the model then stays near zero, and `model.offset.json` says how to get from it to the scan's coordinates. The command points this out when it reads such a scan.

`--help` lists every option, such as `--crop` for a part of the scan and `--triangles` for a smaller model. `--keep-work` keeps the files between the steps.

**Tried with** three.js, F3D and Blender in all three formats, and Babylon.js with GLB. The viewers of Windows, macOS and telephones, and Unity, Unreal, Maya, 3ds Max and SketchUp, were not tried.

### Why Nix, and not only uv or conda

The project uses uv too: it installs the Python packages, at the versions in `uv.lock`. Nix does what uv cannot, because not everything here is a Python package:

- **Blender** is a program of its own. Nix fetches exactly the version this project was tested with and checks it by its hash.
- **System libraries**, such as those for graphics and USB, have to be there for Open3D to load. uv expects them on the computer. Nix brings them.
- **The same surroundings everywhere.** `flake.lock` pins Python, the libraries and the tools. Blender aside, the automatic checks on GitHub run with the same ones as a developer's computer.

conda can install more than Python packages as well. But its community channel conda-forge has neither Blender nor xatlas (looked up on 2026-12-29), so both would have to come from somewhere else.

**What it costs:** you have to install Nix, and the first setup downloads a lot. The driver of an NVIDIA graphics card still has to come from your system.

## How it works

[Open3D](https://www.open3d.org/) builds the surface, [xatlas](https://github.com/jpcy/xatlas) lays it flat for the image with its colours, and Open3D finds the place on the surface of each pixel. The program writes GLB and OBJ itself, and [Blender](https://www.blender.org/) writes FBX. How the parts fit together is in [docs/architecture/scan-to-model.md](docs/architecture/scan-to-model.md), and the reasons behind the choices are in [docs/arcs/closed/2026-12-24-scan-to-model](docs/arcs/closed/2026-12-24-scan-to-model/arc.md).

## Experiment: a church rebuilt by an agent

On the branch [`rebuild`](https://github.com/mzsbz/lidar-to-3d/tree/rebuild) an AI agent, Claude Opus 5.6 in Claude Code, modelled the church of the sample scan anew in Blender, with the scan as its blueprint. It is experimental: one building, and no feature of this program. The pictures and results are in that branch's README.

[![The rebuilt church in the late afternoon](https://raw.githubusercontent.com/mzsbz/lidar-to-3d/rebuild/docs/images/rebuild/main.jpg)](https://github.com/mzsbz/lidar-to-3d/tree/rebuild)

The scan: Good Death's Church, scanned by Paiva, Cogima, Dezen-Kempter and Carvalho, published at [doi.org/10.5281/zenodo.2609498](https://doi.org/10.5281/zenodo.2609498) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Licence

Copyright (C) 2026 Zaid Salihin

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License, version 3 only, as published by the Free Software Foundation. The full text is in [LICENSE](LICENSE). It comes without any warranty.

In short: whoever passes on a program built on this one, or lets others use a changed version over a network, has to offer them its source code under the same licence. Models made with it are not covered by the licence.

Some files come from other projects and keep their own licences. They are listed in [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).
