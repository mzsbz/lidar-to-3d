# Proposal

Tracking issue: #58

## Why

The front of the church is modelled, and beside it stand two rough grey towers. The user judges front and towers together and only then decides whether the arc goes on, so the towers have to reach the same standard first.

## What Changes

This is the second half of step 3 of [the map](../../../../docs/architecture/church-rebuild.md). It fills the region **towers**: 42 entries of `rebuild/church/parts.toml`, which are 39 to 80 without 71, and 211. Entries 71, 201 and 210 stay left out. The scan showed more while the towers were built: 76 and 79 are no things and are left out, 216 to 219 and 221 to 223 are new, and 223 is a cord and 222 the weather vanes that 201 had left out (corrected on 2026-12-28, see design 15).

- **Both towers are modelled** from the scan with the kit: plinths, shafts with sunk panels and round windows, mouldings and cornices, bell chambers with their rooms, bells and beams, gabled cornices and roofs, drums, spires, balls, rods and lightning conductors. The biggest shapes come first and are checked before any detail.
- **Each tower is measured on its own.** They share scripts and never a measured number. The left one may start from run 2 of the tower test.
- **Their marks are traced** and use the kit's cracks, soft tones and light paint from the start.
- **The seams are settled:** the volumes are corrected where the towers meet the front, the nave and the platform.
- **The scan's own points can be drawn** with `view --points` (#50). Thin irons are missing in the scan's mesh, and most of them are on the towers.
- **The check measures every thing on its own.** Today it has one distance for a whole region. Both spires together are 0.8 % of the towers' points, so a spire that is turned or 10 cm too low would pass.
- **The kit gains** light panes in round windows and crumbled lime on the edge of a cornice, which `design-look.md` leaves to the towers. The builders of uneven walls move from the front into the kit, because one region may not read another.
- **Open questions are answered:** the bent things on the bell beams (72), the rear yoke of the right tower (67) and the colour of the foot of the bell chambers (50), and with it the foot of the gable (215).
- **For the user's decision:** the three candidates of warmth are drawn again with finished towers, and the review page is made with every new or corrected entry as a card.

This change does not stop for the user. What was decided in their place is in the design, with the reasons.

Left out: the nave, the ground, the choice of the light, and publishing the page. Cameras, light directions, exposure and the approved look of the kit stay. Nothing in `src/` changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `rebuild-blueprint`: any place can also be drawn from the scan's own points.
- `rebuild-checks`: each thing has its own distance to the scan, with a limit.
- `rebuild-kit`: single panes of a round window can differ, and the edge of a moulding can be crumbled.

## Impact

- **Code:** `rebuild/church/regions/towers.py` and the new folder `rebuild/church/towers/`; `rebuild/church/volumes.py`; `rebuild/church/kit/`, with builders that move there from `rebuild/church/front/`; `rebuild/checks.py`, `drawings.py`, `page.py`, `__main__.py`.
- **Data:** new files in `rebuild/church/outlines/`; corrected places and notes, and new entries from 216 on, in `parts.toml`; reasons in `reasons.toml`.
- **Documents:** `rebuild/README.md`, `design-look.md`, `design-blueprint-and-checks.md`, and a new dated document on the towers in the arc's folder.
- **Dependencies:** none. Nothing needs a GPU, and no model's API is called.
- **CI** has neither Blender nor the scan. Its green says nothing about how the towers look or how near they are to the scan.
