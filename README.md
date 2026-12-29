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

## What it took

**Speed and efficiency were not part of the experiment.** The question was how good the result can get, and nothing was done to get there with less. So these numbers do not say what such a rebuild has to cost.

| | |
| --- | --- |
| From the first idea to the finished church | about 93 hours, 25 to 29 December 2026 |
| Of these, with at least one agent at work | about 79 hours |
| Working hours of all agents together | about 102, because two changes were often built at the same time |
| Tokens written by the model | 11.6 million |
| Tokens read by the model | 1.6 billion, of which 96 % were earlier context read again from the cache |

**By step.** Each step includes its plan, its tools, its tests and its pull request:

| Step | Working hours | Tokens written | Share of the tokens |
| --- | --- | --- | --- |
| Research and trials with one tower | 1.6 | 0.42 million | 4 % |
| Tools, parts list, rough shapes | 9.7 | 1.02 million | 9 % |
| Materials and repeated parts | 7.6 | 1.07 million | 9 % |
| Front | 11.7 | 1.43 million | 12 % |
| Towers | 18.4 | 1.87 million | 16 % |
| Nave and rear wing | 36.1 | 3.85 million | 33 % |
| Ground around the church | 14.2 | 1.44 million | 12 % |
| Light, cameras, last colours | 1.5 | 0.11 million | 1 % |
| Leading the work and talking with the user | 1.4 | 0.41 million | 3 % |

**Building against testing and measuring.** Only about a sixth of the hours and a quarter of the tokens went into building. Most went into finding out what the scan shows, and whether the result is right:

| What it went into | Working hours | Share | Tokens written | Share |
| --- | --- | --- | --- | --- |
| **Building:** writing the modelling scripts and the tools, and running the build | 18 | 17 % | 2.6 million | 23 % |
| **Measuring** the scan and the distance to it | 13 | 12 % | 2.8 million | 24 % |
| **Looking:** drawing pictures and comparing them with the scan | 22 | 21 % | 2.5 million | 21 % |
| **Testing:** automatic tests, the full check, building twice | 38 | 37 % | 0.9 million | 7 % |
| Planning, reading, records, closing each change | 11 | 10 % | 2.5 million | 21 % |
| Leading the work and talking with the user | 1.4 | 1 % | 0.4 million | 3 % |

The same by step, without planning and reading. Each field has the working hours and the million tokens written:

| Step | Building | Measuring | Looking | Testing |
| --- | --- | --- | --- | --- |
| Research and trials with one tower | 0.1 h, 0.01 | 0.4 h, 0.17 | 0.9 h, 0.17 | none |
| Tools, parts list, rough shapes | 0.8 h, 0.30 | 1.0 h, 0.14 | 0.8 h, 0.19 | 6.4 h, 0.15 |
| Materials and repeated parts | 2.0 h, 0.33 | 0.5 h, 0.11 | 1.2 h, 0.24 | 3.3 h, 0.16 |
| Front | 2.0 h, 0.34 | 1.3 h, 0.40 | 2.6 h, 0.32 | 4.8 h, 0.08 |
| Towers | 2.2 h, 0.43 | 2.5 h, 0.53 | 5.3 h, 0.41 | 7.4 h, 0.10 |
| Nave and rear wing | 9.0 h, 0.82 | 4.8 h, 1.17 | 7.4 h, 0.91 | 11.9 h, 0.24 |
| Ground around the church | 1.8 h, 0.40 | 2.1 h, 0.24 | 3.3 h, 0.22 | 3.8 h, 0.12 |
| Light, cameras, last colours | 0.0 h, 0.01 | 0.0 h, 0.01 | 0.3 h, 0.02 | 0.5 h, 0.01 |

What the three consisted of:

| | Hours |
| --- | --- |
| **Measuring** | **13** |
| The model writing the measuring scripts and thinking about the numbers | 6.7 |
| Its own small scripts running | 4.9 |
| The tools for views, sections and heights running | 1.0 |
| **Looking** | **22** |
| Cropping pictures, putting them side by side, opening them | 9.7 |
| The model judging them and writing the scripts for it | 6.0 |
| Drawing them in Blender | 5.1 |
| Not clear which | 1.0 |
| **Testing** | **38** |
| Automatic tests, started by the agents | 13.2 |
| The full check against the scan, or that of one region | 11.1 |
| All project checks, started by the agents | 4.3 |
| Building twice, to prove that nothing differs | 4.0 |
| All project checks again, before each push | 2.4 |
| The model writing tests | 1.9 |
| Lint and types | 1.1 |

| Who wrote the tokens | Share |
| --- | --- |
| The agent that models | 74 % |
| The agent that builds the tools and tests | 13 % |
| Planning | 5 % |
| The leading session | 3 % |
| Trials, research and closing each change | 5 % |

The numbers were counted from the logs of Claude Code. The totals and the tokens of each step are as logged. **The split by kind of work is an estimate:** a program sorted some 39,000 commands and file accesses by what they do, a step that did several things was divided or given to the longest of them, and waiting counts as the command that was waited for. About half of the hours for testing are such waiting.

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
