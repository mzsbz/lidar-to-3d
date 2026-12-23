# Proposal

Tracking issue: #11

## Why

The command thins a scan and then stops, because nothing builds a surface yet. The rules for that stage were settled on 2026-12-22 in `docs/arcs/open/scan-to-model/design-meshing.md`. They need the detail of the working cloud, which no file records, so the same sitting amended the map.

## What Changes

Region: meshing in `docs/arcs/open/scan-to-model/map.md`, plus what its amendment 2 requires in the spine and ingest.

- **Meshing is built.** It turns the working cloud into a mesh of about 1 million triangles by the rules in `design-meshing.md`: gaps up to a limit, 18 cm on the church, are closed, larger openings stay open, loose pieces smaller than that are removed, and the surface faces outward.
- **One measure decides every length.** It is the larger of the detail and the distance between the points, and the limit is ten times that. So a coarse scan is judged by what its points can show, without a threshold where the rules change.
- **New option `--triangles COUNT`**, checked before any work starts.
- **The working cloud records its detail** next to the shift, exactly. Meshing reads it from there.
- **Ctrl-C works during the long steps.** Open3D does not let Python react while it computes, up to 80 s on the church. So meshing runs in a process of its own, which can be ended at any moment, and whose end is explained when memory runs out.
- **A run that cannot fit is refused early.** Before the expensive steps, meshing estimates the memory it needs and names a `--detail` that fits.
- **Open3D's own output stays hidden**, unless meshing fails unexpectedly. Then it is part of the message.

After this change the command does ingest and meshing for real and stops at texturing, or at export when the scan has no colours. With `--keep-work` the mesh stays.

Measuring showed that some rules in `design-meshing.md` need a dated entry. The design lists them under "Entries for the rules", and a task adds them. The main ones:

- Taking "outward" from the highest points alone turned the church inside out. The side is now decided by what can be seen from outside, in many directions.
- The rules measured everything by the detail alone, and a scan coarser than its detail fell apart. On 2026-12-23 the user chose a function of point density and size instead.
- When the memory is too small, the run stops and names a `--detail`. The user confirmed this on 2026-12-23.

## Capabilities

### New Capabilities

- `pipeline-meshing`: how the working cloud becomes the mesh, what is closed, left open and removed, what the user learns on the way, and what stops the stage.

### Modified Capabilities

- `pipeline-command`: the option `--triangles`, and the first stage that is not built is now texturing or export.
- `pipeline-stage-files`: the working cloud holds its detail.
- `pipeline-ingest`: ingest records the detail it used.

## Impact

- Code in `src/lidar_to_3d/`: `meshing.py` gains the stage, and a new `facing.py` decides which side is outside. `workers.py` can also run one function in a process that can be ended, and now serves two stages. `ingest.py` writes the detail. `cli.py` and `pipeline.py` carry the option. Small text helpers move from `ingest.py` to a shared `messages.py`.
- Tests: shapes with known gaps, pieces and sides, small enough for CI. `tests/check_sample_scan.py` covers meshing on the real scan and is run by hand.
- No new dependency.
- On the church meshing takes about 3.5 minutes and 7.5 GB of memory at the peak.
- Docs: `arc.md` ticks meshing, `design-meshing.md` gets its entries, and `openspec/config.yaml` gets a rule on long Open3D calls.
