# Proposal

Tracking issue: #54

## Why

The church stands as rough grey shapes. Before a region is modelled, all regions need the same materials and the same builders for what repeats, or each would invent its own red wall and its own window. The look was settled with the user in [design-look.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md). Its hardest part, a worn red wall whose repairs lie where the scan shows them, has only been tried once in throwaway code, and that try was too even and too clean.

## What Changes

This is step 2 of [the map](../../../../docs/architecture/church-rebuild.md). It fills the region **kit**, and adds to the shared tools what the kit needs.

- **The red wall first.** A piece of the right nave wall, 5.1 by 4.6 m, is made with the kit's real material and shown to the user beside the scan. No other wall plaster is made and the change does not land before the user has accepted it.
- **Outlines.** Repairs, faded areas, stains, cracks and writing are measured points in text files in git, one file for each wall. One command proposes outlines from the scan, another draws the recorded ones over it. The modeller decides. Only the sample piece is traced here.
- **Outlines on a wall.** A tool puts them on a wall's own mesh, where the materials read them. No picture is involved, and each repair can carry its number of the parts list.
- **The rule for region scripts is reworded.** They still open no files and hold no picture of the scan. The build now reads the outlines and hands them over.
- **The kit:** the materials of the design, and six builders: window, round window, balcony, door, moulding and tiled roof. Tubes and swept profiles become shared shapes.
- **Film pictures.** Late afternoon and overcast light and six film cameras, drawn by one command.
- **Samples.** One command draws everything in the kit in both lights, without a region, and puts it on one sheet for the user.
- **Entry 13 of the parts list**, the leaves of the main door, becomes *partly seen*. The user asked for it. Their approval of the list stays as it is until they approve the changed one.
- **A second build is also compared by what is stored on the meshes**, because that is where the outlines now are.

Left out: every region, the outlines of all other walls, new trees with leaves and bark, ground beyond the scan, proposals for stains on white walls, baking, and a real-time version. The eight cameras that compare scan and church, their light and the limits of the checks do not change. Neither does anything in `src/`.

## Capabilities

### New Capabilities

- `rebuild-outlines`: how marks on the walls are recorded, proposed, looked at and put on a wall.
- `rebuild-kit`: the materials and builders that regions share, and the samples on which they are judged.
- `rebuild-film`: the lights and cameras of the pictures for judging the look.

### Modified Capabilities

- `rebuild-assembly`: the build reads outlines and hands them to regions, compares what is stored on meshes, and says what counts as a picture of the scan.
- `rebuild-parts-list`: a correction after the review neither removes nor moves the day of the user's review.

## Impact

- **Code:** new `rebuild/outlines.py`, `rebuild/shapes.py`, `rebuild/samples.py`, `rebuild/church/kit/`, `rebuild/church/outlines/`, and scripts in `rebuild/for_blender/`. Changes in `assembly.py`, `building.py`, `drawings.py`, `__main__.py`, `for_blender/build.py`, `for_blender/site.py` and `for_blender/pictures.py`.
- **Data:** `rebuild/church/building.toml` gets the film cameras, `rebuild/church/parts.toml` the corrected entry.
- **Rules and prompts:** `rebuild/README.md`, `openspec/config.yaml`, `.claude/agents/modeller.md`.
- **Dependencies:** none. Nothing needs a GPU, and no model's API is called.
- **People:** the change stops for the user twice, after the red wall and at the end with the sheet.
