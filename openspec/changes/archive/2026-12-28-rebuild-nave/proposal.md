# Proposal

Tracking issue: #59

## Why

Behind the modelled front and the towers the church is still a grey box. The nave and the rear wing are the rest of the building: without them the main picture shows a bare side wall, and the right side, the roof and the back cannot be shown at all.

## What Changes

This is steps 4 and 5 of [the map](../../../../docs/architecture/church-rebuild.md) in one change. It fills the regions **nave** (40 entries of `rebuild/church/parts.toml`: 81 to 118 without 101, and 203, 212, 213) and **rear_wing** (45 entries: 119 to 161, 204 and 214). Entries 101, 191 and 206 stay left out.

- **Both regions are modelled** from the scan with the kit, in the condition the scan shows and to the standard of the front, also at the back: long red walls with their repairs, windows with balconies, side doors, tiled roofs, cornices and low walls, barred windows, drain pipes, the gable of the rear wing.
- **The walls and roofs follow their measured shape.** The right nave wall leans outwards by 21 mm for each metre up, the left one by 2 mm, and the large roof sags by up to 13 cm.
- **The left nave wall is finished where glare and leaves hide it**, in the manner of the right one. Those places are marked *invented*.
- **The kit gains** tiled roofs that follow an uneven surface, single tiles that are lighter or darker, tiles with half the triangles, and one builder for the low walls with piers that both regions have.
- **The check gains three things.** It searches faster and with a third of the memory, because at the size of the finished church it would need more than this machine has. It measures tiles at their mean surface, because the scan shows the roof and not the wave of a tile. And it finds holes through which light falls into the closed rooms.
- **Three film cameras are added**, for the left side and both rear corners. The six existing ones hardly show them.
- **The map is amended:** this change runs beside `rebuild-towers`, with a second `modeller`, and before the user has judged the front. The user decided that on 2026-12-27.
- **Near the end `main` is merged** with the finished towers, and the seams are looked at together.
- **The afternoon light becomes 4300 K** in place of 3700. The user chose it on 2026-12-28, when they approved the front with its towers.

This change does not stop for the user. What was decided in their place is in the design, with the reasons.

Left out: the ground and the trees, the inside of the church, and publishing the page. The numbers of the towers are not touched. Nothing in `src/` changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `rebuild-checks`: tiles are measured at their mean surface, and a closed room has to be closed.
- `rebuild-kit`: a tiled roof can follow an uneven surface, and single tiles can differ.
- `rebuild-film`: the church has nine film cameras in place of six.

## Impact

- **Code:** `rebuild/church/regions/nave.py` and `rear_wing.py` with new folders `rebuild/church/nave/` and `rebuild/church/rear_wing/`; the numbers of these two regions in `rebuild/church/volumes.py`; `rebuild/church/kit/roofs.py` and a new file for low walls; `rebuild/surface.py`, `checks.py`, `thin.py`, `assembly.py`, `building.py`, `page.py`.
- **Data:** new files in `rebuild/church/outlines/`; corrected places and notes, and new entries **from 224 on**, in `parts.toml`; reasons in `reasons.toml`; cameras and rooms in `building.toml`.
- **Shared with `rebuild-towers`:** who owns what is in design 3. Both changes add to `rebuild-checks` and `rebuild-kit`, and never to the same requirement.
- **Documents:** `map.md`, `arc.md`, `design-look.md`, `design-blueprint-and-checks.md`, `rebuild/README.md`, and a new dated document on the nave and the rear wing in the arc's folder.
- **Dependencies:** none. Nothing needs a GPU, and no model's API is called.
- **CI** has neither Blender nor the scan. Its green says nothing about how these regions look or how near they are to the scan.
