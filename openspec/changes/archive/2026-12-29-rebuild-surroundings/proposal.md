# Proposal

Tracking issue: #64

## Why

The church is modelled on all sides, and it stands on a rough grey sheet that ends in mid-air over a dark plain. No picture looks finished before the ground is. The user sees the finished church next.

## What Changes

This is step 6 of [the map](../../../../docs/arcs/open/agent-rebuild/map.md). It fills the region **surroundings**: entries 162 to 190 of `rebuild/church/parts.toml`, and what this change adds to them. The user decided on 2026-12-28 that nothing goes on beyond the scan, that the ground gets a clean edge there, that what the scan shows only in part is left out, and that there are no trees.

- **The ground as captured:** forecourt, both sides and the back from measured heights every half metre, with raised paths, ramp, both stairs, railings, lawns and bank. It meets every wall, stair and side door, also the two rear doors, below which black gaps stand open today.
- **A clean edge** of five straight sides just inside the scanned ground, with a plain side 40 cm high. 8.5 % of the ground inside it has few or no points and is filled in from beside.
- **What goes:** all trees and shrubs, the kerbs of street and lawns, which the scan cuts off, and the piece of street. They stay on the list as *leave out*, and the ground below them is closed.
- **Grass that stands up** near film cameras, on the lawns and the bank.
- **The parts list is corrected.** Forecourt and ground beside the church are no asphalt but small set stones of about 6 cm, with flower shapes and borders of light stones. The kit gains this paving.
- **A quiet floor in the film pictures** that fades into the horizon and does not change the light on the church. It is no part of the model.
- **A written reason can say how far it reaches**, so that one for uneven grass cannot excuse a lawn at the wrong height.

Left out: cameras, sun and exposure, the last look of the whole (step 7), and publishing the page. Nothing in `src/` changes.

## Capabilities

### New Capabilities

- `rebuild-surroundings`: the ground around a rebuilt building, its edge, and what stands on it.

### Modified Capabilities

- `rebuild-blueprint`: the heights of the ground can be measured as a table.
- `rebuild-checks`: a reason for a distance can say how far it reaches.
- `rebuild-film`: film pictures show a neutral floor around the edge of the ground.
- `rebuild-kit`: paving of small stones that follows borders.

## Impact

- **Code:** `rebuild/church/regions/surroundings.py` and a new folder `rebuild/church/surroundings/`; the surroundings in `rebuild/church/volumes.py`; `rebuild/church/kit/ground.py`; `rebuild/for_blender/`, `rebuild/assembly.py`, `ground.py`, `heights.py`, `checks.py`, `film.py`, `page.py`, `__main__.py`.
- **Data:** a table of heights and outlines of the ground; corrected notes and new entries in `parts.toml`; reasons in `reasons.toml`; the floor in `building.toml`.
- **Documents:** `rebuild/README.md`, the arc's `map.md`, `arc.md`, `design-look.md` and `design-blueprint-and-checks.md`, and a new dated document beside them.
- **Order:** groups 1 and 2 do not wait for `rebuild-nave` (#59), the rest does.
- **Dependencies:** none. Nothing needs a GPU, and no model's API is called.
- **CI** has neither Blender nor the scan. Its green says nothing about how the surroundings look.
