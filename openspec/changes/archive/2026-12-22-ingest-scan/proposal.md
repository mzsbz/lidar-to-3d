# Proposal

Tracking issue: #8

## Why

The command stops at its first stage, because nothing reads the scan yet. Loading the sample scan whole takes 14.2 GB on a machine with 15 GB, so ingest has to read it in pieces. Its rules were settled on 2026-12-22 in `docs/arcs/open/scan-to-model/design-ingest.md`, and that sitting also amended the map: a scan may have no colours, the model gets a third format, and export needs the shift. The code and two specs still describe the state before that.

## What Changes

Region: ingest in `docs/arcs/open/scan-to-model/map.md`, plus the boundary changes its amendment 1 requires in the spine, texturing and export.

- **Ingest is built.** It reads the scan in pieces and writes the working cloud and, when the scan has colours, the colour cloud, by the rules in `design-ingest.md`. A damaged scan stops the run.
- **New option `--detail METRES`** sets how fine the working cloud is. Without it, the detail follows the size of the scan.
- **New option `--move-to-origin`** asks for a model near zero instead of at the scan's coordinates. This change carries it to export and defines which files the model then has.
- **FBX is a third model format**, chosen by the extension `.fbx`.
- **Colours are optional.** Without a colour cloud the pipeline skips texturing, says so, and hands the mesh to export.
- **The model's files** depend on the format, on whether it has a texture, and on `--move-to-origin`. The offset file `<name>.offset.json` belongs to the model whenever the model file cannot say where it stands: for every OBJ, and for a GLB or FBX with `--move-to-origin`. One place in the code decides that. The check before the run covers every name the model could have.
- **The shift is always there.** Every scan is shifted near zero by whole metres while the run works on it.
- **Clearer failures.** A working folder that cannot be deleted no longer ends a successful run with a traceback. An operating system error during ingest, such as a full disk, becomes a message.
- **The project's rule on Open3D readers** in `openspec/config.yaml` also covers files that end too early (#6). The same file and `pyproject.toml` name FBX, and the term "model" allows for a grey one.

Meshing, texturing and export stay unbuilt. In particular, writing FBX, putting the transform into a model and calling the writer of the offset file are export's work. After this change a run on the church does ingest for real and stops at meshing; with `--keep-work` both clouds stay.

## Capabilities

### New Capabilities

- `pipeline-ingest`: which scans can be used, how their points become the two clouds, what the user is told meanwhile, and what stops the stage.

### Modified Capabilities

- `pipeline-command`: the options `--detail` and `--move-to-origin`, FBX, a run without texturing, which names are checked before the run, refusal of unusable colours, a working folder that cannot be deleted, and errors from the operating system. The first unbuilt stage is now meshing.
- `pipeline-stage-files`: every scan is shifted, the colour cloud is optional, the model's files depend on format, texture and option, the offset file is defined, and a cloud never holds a position that is not finite.

## Impact

- Code in `src/lidar_to_3d/`: `ingest.py` gains the stage. New `ply.py` and `workers.py` serve it and belong to its region. `pipeline.py`, `cli.py` and `export.py` follow the amendment. `meshing.py` changes only in how it writes its file, so that a full disk is reported as such.
- Tests: new ones for reading, averaging, processes and Ctrl-C, all small enough for CI. `tests/check_sample_scan.py` checks time, memory and point counts on the real scan and is run by hand.
- No new dependency. The command starts one process per processor while it reads a scan larger than about 16 MB.
- Disk: besides the clouds, ingest needs room next to the output for the thinned points of each piece, 2.2 GB for the sample scan, and deletes them when it ends.
- Docs: `arc.md` ticks ingest. `design-ingest.md` gets a dated entry for what building it added.
- Closes the gap described in #6.
