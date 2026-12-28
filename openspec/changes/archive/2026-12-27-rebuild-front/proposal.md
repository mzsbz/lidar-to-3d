# Proposal

Tracking issue: #56

## Why

The kit has the materials and the repeated parts, but the front of the church is still rough grey shapes. It comes first among the regions, because it has the hardest shapes and stands in the main shot. The user judges it together with the towers, which follow in `rebuild-towers`.

## What Changes

This is the first half of step 3 of [the map](../../../../docs/architecture/church-rebuild.md). It fills the region **front**: 36 entries of `rebuild/church/parts.toml`, which are 1 to 38 without 14, 18 and 37, and the new entry 215, the foot of the gable. Entries 18 and 202 are left out, as the user decided. Entries 14 and 37 were planned as things to build. The scan showed that they are the ends of the open door leaves and gaps in the scan (corrected on 2026-12-27, see design 16).

- **The front is modelled** from the scan with the kit: wall, blue band, mouldings, large cornice, curved gable, clock, cross, three windows with balconies, main door, platform, steps and railings. The biggest shapes come first and are checked before any detail.
- **Its marks are traced:** cracks, stains, joints, smears, dust and scored lines. A mark that has no entry of its own belongs to the wall it lies on.
- **The volumes are corrected and completed** where the front meets the towers and the nave.
- **The kit learns two things:** cement can show marks, and a stain can run sideways.
- **A region may have several files**, because the front is too long for one.
- **One region can be checked alone.** The full check takes 7 minutes today.
- **Film pictures:** the warmth of the afternoon becomes one number that can be tried from the command line, the scan can be drawn from the film cameras, and three cameras are framed so that nothing is cut off. Three candidates of warmth are drawn for the user, who chooses after the towers.
- **The limits of the four checks are looked at again**, with measured values.
- **Two rules in the arc's documents change:** no design sitting for each region, and no question to the user about a doubtful mark. The user asked for less to decide.

This change does not stop for the user. What was decided in their place is in the design, with the reasons.

Left out: the towers, the nave, the ground, views from the scan's own points (#50), and the choice of the light. Nothing in `src/` changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `rebuild-assembly`: a region's script may be divided into several files.
- `rebuild-outlines`: a stain can say which way it runs, and a mark without an entry of its own belongs to its wall.
- `rebuild-checks`: one region can be checked alone.
- `rebuild-film`: the warmth of the afternoon can be tried, the scan can be drawn from the film cameras, and the framing shows the whole front.

## Impact

- **Code:** `rebuild/church/regions/front.py` and the new folder `rebuild/church/front/`; `rebuild/church/volumes.py`; `rebuild/church/kit/plaster.py`, `stone.py` and their samples; `rebuild/assembly.py`, `outlines.py`, `film.py`, `checks.py`, `__main__.py`; `rebuild/for_blender/marks.py` and `pictures.py`.
- **Data:** new files in `rebuild/church/outlines/`; three cameras in `building.toml`; `parts.toml`, with one new entry, two that are left out and corrected places and notes; `reasons.toml` if a failure has a reason in the scan.
- **Documents:** `rebuild/README.md`, and in the arc's folder `map.md`, `design-look.md` and `design-blueprint-and-checks.md`.
- **Dependencies:** none. Nothing needs a GPU, and no model's API is called.
- **CI** has neither Blender nor the scan. Its green says nothing about how the front looks or how near it is to the scan.
