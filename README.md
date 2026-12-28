# lidar-to-3d: the rebuilt church

> **This is the experimental `rebuild` branch.** The program `lidar-to-3d`, which turns a scan into a textured model with one command, lives on [`main`](https://github.com/mzsbz/lidar-to-3d). This branch has the program too, and on top of it the experiment described here.

![The rebuilt church in the late afternoon](docs/images/rebuild/main.jpg)

**The experiment:** can an AI agent build a clean, good-looking 3D model of a real building, with a laser scan as its only blueprint? Claude Opus 5.6, working in Claude Code, rebuilt the whole of Good Death's Church in Blender scripts. No surface and no photo of the scan is in the result: every wall, window, tile and stain is modelled anew from measurements.

## Scan and rebuild

On the left the scan, as `lidar-to-3d` turns it into a model. On the right the rebuilt church from the same place. Trees, people, poles and the car were left out on purpose, the main door is closed, and the ground ends where the scan ends.

![From the air: scan and rebuild](docs/images/rebuild/air-scan-and-rebuild.jpg)

![The right side: scan and rebuild](docs/images/rebuild/right-side-scan-and-rebuild.jpg)

The wear is that of the real building. Repairs, peeled paint, cracks and stains were traced from the scan and copied in new materials.

## Results

As of 2026-12-29. The distance is that from the scan's points to the nearest rebuilt surface.

| Part | Triangles | Median distance | Within 2 cm |
| --- | --- | --- | --- |
| Front | 454,056 | 1.0 mm | 97.3 % |
| Towers | 518,088 | 0.7 mm | 97.6 % |
| Nave | 1,184,772 | 1.2 mm | 99.0 % |
| Rear wing | 593,616 | 1.4 mm | 98.3 % |
| Ground, paving, grass | 517,366 | 2.6 mm | 95.6 % |

- **238 things** are on the parts list. 202 are built and 36 are left out. Each built one is marked as seen, partly seen or invented.
- **The last full check left nothing open.** Where a thing lies further from the scan than allowed, [reasons.toml](rebuild/church/reasons.toml) says why, for example because leaves hid the stairs at the side from the scanner.
- **It comes out the same every time.** One command builds the church from its scripts, and two builds on the same computer do not differ.

## Pictures

| | |
| --- | --- |
| ![The front](docs/images/rebuild/straight-on.jpg) | ![The main door](docs/images/rebuild/door.jpg) |
| ![The left bell chamber](docs/images/rebuild/belfry.jpg) | ![From the air](docs/images/rebuild/air.jpg) |
| ![The right side](docs/images/rebuild/right-side.jpg) | ![The left side](docs/images/rebuild/left-side.jpg) |
| ![From behind, right](docs/images/rebuild/back-right.jpg) | ![From behind, left](docs/images/rebuild/back-left.jpg) |

The sun does not stand in the same place in all of them. The left side, the back and the view from the air have a sun of their own, because they would lie in the shade otherwise.

## What to know

- **Some of it is invented**, where the scan shows nothing: the waves of the roof tiles, the place of each paving stone, every blade of grass, many of the marks on the left wall, and the cut edge of the ground. The [records of each part](docs/arcs/closed/2026-12-29-agent-rebuild/) list it all.
- **It is one building, not a tool for any building.** The scripts in `rebuild/church/` are this church. The tools around them, for measuring, tracing and checking, take another building's folder as well, but only a small test house was tried.
- **It is made for still pictures.** There is no version for games or the web, and no interior.
- **Known weak points:** the paving is dark in the low sun, and the cement beside the left bell chamber is too black. A full check takes 18 minutes, longer than planned ([#67](https://github.com/mzsbz/lidar-to-3d/issues/67)). All open problems have the label [`rebuild`](https://github.com/mzsbz/lidar-to-3d/issues?q=is%3Aissue+is%3Aopen+label%3Arebuild).

## Building the church

It needs Linux on x86-64 and [Nix](https://nixos.org/download/) with flakes. The scan is not needed for this.

```sh
git clone --branch rebuild https://github.com/mzsbz/lidar-to-3d
cd lidar-to-3d
sh scripts/project.sh setup
nix develop --command uv run python -m rebuild build
nix develop --command uv run python -m rebuild film --light afternoon
```

The first command of `rebuild` writes `out/church/church.blend` in about two minutes, the second one the pictures to `out/church/film/`. A graphics card is not needed, but pictures take much longer without one.

Comparing the church with the scan needs the scan itself and the model that `lidar-to-3d` makes from it. How that works, and how the scripts are written, is in [rebuild/README.md](rebuild/README.md). The whole story, with the trials that lost, is in the [record of the project](docs/arcs/closed/2026-12-29-agent-rebuild/arc.md).

## The scan

Good Death's Church, scanned by Paiva, Cogima, Dezen-Kempter and Carvalho, published at [doi.org/10.5281/zenodo.2609498](https://doi.org/10.5281/zenodo.2609498) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The pictures on the left above are drawn from it.

## Licence

Copyright (C) 2026 Zaid Salihin

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License, version 3 only, as published by the Free Software Foundation. The full text is in [LICENSE](LICENSE). It comes without any warranty.

In short: whoever passes on a program built on this one, or lets others use a changed version over a network, has to offer them its source code under the same licence. Models made with it are not covered by the licence.

Some files come from other projects and keep their own licences. They are listed in [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).
