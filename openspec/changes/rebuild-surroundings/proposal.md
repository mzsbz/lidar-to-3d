# Proposal

Tracking issue: #64

## Why

The church is modelled on all sides, and it stands on a rough grey sheet that ends in mid-air over a dark plain. In the main picture about three quarters of the ground that one sees lies beyond the scan, so no picture looks real before the surroundings do. The user sees the finished church next.

## What Changes

This is step 6 of [the map](../../../docs/arcs/open/agent-rebuild/map.md). It fills the region **surroundings**: entries 162 to 190 of `rebuild/church/parts.toml`, and what this change adds to them. The car, people, poles, signs, cables, the blue board, the cloth and the scanned trees stay out.

- **The ground as captured:** forecourt, both sides and the back from measured heights every half metre, with kerbs, raised paths, ramp, both stairs, railings, lawns and bank. It meets every wall, stair and side door, also the two rear doors, below which black gaps stand open today.
- **The parts list is corrected.** The forecourt and the ground beside the church are no asphalt, as the list says, but small set stones of about 6 cm, with flower shapes and borders of light stones. Only the street is asphalt. The kit gains this paving.
- **Seven new trees and the shrubs**, grown by script inside the crowns that the scan shows, in three kinds, with single leaves. They hide no more of the church than the scanned ones do.
- **Grass that stands up** where a film camera comes near, and as a material elsewhere.
- **Ground beyond the scan:** street and land go on and end behind groups of trees. All of it is marked *invented*, stays neutral, has no building in it, and is kept apart from what was measured.
- **Copies:** leaves, grass and far trees are kept once and placed many times, so that the church file stays small and the check stays fast.
- **The checks learn four things:** copies and what lies beyond the scan are placed and counted but never measured against the scan; how much of the church trees hide from each film camera; whether the ground reaches the walls and the horizon; and how far a written reason reaches, so that one for uneven grass cannot excuse a lawn at the wrong height.

This change does not stop for the user. What was decided in their place is in the design, with the reasons.

Left out: the light, the cameras and the exposure, the last look of the whole (step 7), and publishing the page. Nothing in `src/` changes.

## Capabilities

### New Capabilities

- `rebuild-surroundings`: what stands around a rebuilt building, namely ground, plants and invented land, and how it stays honest and out of the building's way.

### Modified Capabilities

- `rebuild-assembly`: things that repeat many times are kept once, with their places.
- `rebuild-blueprint`: the heights of the ground can be measured as a table.
- `rebuild-checks`: a reason for a distance can say how far it reaches.
- `rebuild-kit`: paving of small stones that follows borders.

## Impact

- **Code:** `rebuild/church/regions/surroundings.py` and the new folder `rebuild/church/surroundings/`; the surroundings in `rebuild/church/volumes.py`; `rebuild/church/kit/ground.py`; `rebuild/for_blender/`, `rebuild/assembly.py`, `checks.py`, `film.py`, `page.py`, `__main__.py`.
- **Data:** a table of heights and outlines of the ground; corrected notes and new entries in `parts.toml`; reasons in `reasons.toml`; the share that trees may hide in `building.toml`.
- **Documents:** `rebuild/README.md`, `design-look.md`, `design-blueprint-and-checks.md`, and a new dated document in the arc's folder.
- **Order:** the branch starts before `rebuild-nave` (#59) is merged. The first task waits for that.
- **Dependencies:** none. Nothing needs a GPU, and no model's API is called.
- **CI** has neither Blender nor the scan. Its green says nothing about how the surroundings look.
