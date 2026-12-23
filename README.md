# lidar-to-3d

Turns a LiDAR scan (a PLY point cloud) into a textured 3D model that opens in an ordinary viewer.

**Not finished yet.** The command reads a scan of any size, builds a surface of about 1 million triangles from it and puts the scan's colours on it. Only writing the finished model (GLB, FBX or OBJ) is missing. Until that is built, the command stops there and says so.

## Running it

It needs Linux on x86-64 and [Nix](https://nixos.org/download/) with flakes. Nix brings everything else, Blender included.

```sh
sh scripts/project.sh setup
nix develop --command uv run lidar-to-3d scan.ply -o model.glb --keep-work
```

`--keep-work` keeps the files between the steps, among them the surface with its colours. `--help` lists every option.

## How it works

[Open3D](https://www.open3d.org/) builds the surface, [xatlas](https://github.com/jpcy/xatlas) lays it flat for the image with its colours, and Open3D finds the place on the surface of each pixel. [Blender](https://www.blender.org/) will write the finished model. The plan and the reasons behind it are in [docs/arcs/open/scan-to-model](docs/arcs/open/scan-to-model/arc.md).

## Licence

Copyright (C) 2026 Zaid Salihin

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License, version 3 only, as published by the Free Software Foundation. The full text is in [LICENSE](LICENSE). It comes without any warranty.

In short: whoever passes on a program built on this one, or lets others use a changed version over a network, has to offer them its source code under the same licence. Models made with it are not covered by the licence.

Some files come from other projects and keep their own licences. They are listed in [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).
