# Proposal

Tracking issue: #21

## Why

Part of the underside of the raccoon figurine's base faces inward. Programs that hide the back of a surface show a hole there. Other objects with a flat or slightly hollow underside are affected too. The cause is found: meshing never looks at a surface from below, so an underside gets its side from its surroundings, and that does not always reach its middle.

## What Changes

Region: meshing in `docs/arcs/open/scan-to-model/map.md`, only `src/lidar_to_3d/facing.py`. The map stays as it is.

- **Undersides face down.** Every part of the surface is also looked at from below. Such a look counts very little, 0.003 of one from above, so it decides only where nothing better is known.
- **What is decided spreads further**, over 100 rounds instead of 30, so that it reaches the middle of a wide underside.
- **Accepted by the user: ground hidden from above can turn over a little**, under trees or under a wide low roof. What can be seen from above hardly changes.
- **Accepted by the user: a strip along thin edges**, which faced inward before, gets slightly wider.
- **Tests for undersides**, which did not exist: a figurine on a hollow base, boxes, ground under roofs, and finished meshes seen from below.

**Not solved:** small flat boxes whose sides run along the axes of the scan. They get better, but part of their underside can still face inward (#26). The strip along thin edges is #27. `design.md` has the numbers.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-meshing`: the requirement "The surface faces outward" covers undersides, and says what may happen to covered ground and near thin edges.

## Impact

- Code: `src/lidar_to_3d/facing.py`. Tests: `tests/test_facing.py`, `tests/test_meshing.py`, `tests/shapes.py`. No new dependency, no new option, no new message.
- Time: deciding the side took 26 s instead of 16 s on the church in a trial, out of 225 s for meshing. Memory should not change.
- Docs: `design-meshing.md` and `arc.md` of the arc. `docs/HANDOFF.md` is written by the parent session.
