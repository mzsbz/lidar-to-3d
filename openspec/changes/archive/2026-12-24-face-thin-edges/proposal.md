# Proposal

Tracking issue: #27

It also solves #26. The parent session closes that issue after the merge.

## Why

A strip along the thin edge of a stone tool faces inward, and so does part of the underside of small flat boxes. Programs that hide the back of a surface show holes there. Both causes are now known, and one small change to how neighbouring points influence each other removes both.

## What Changes

Region: meshing in `docs/arcs/open/scan-to-model/map.md`, only `_decide` in `src/lidar_to_3d/facing.py`. The map stays as it is.

- **Neighbours are compared by where they lie, not only by how alike their normals are.** Points on the top and on the bottom of a thin edge no longer push each other to the same side, and the sides of a box can correct its underside.
- **Tests for thin shapes:** a plate, an upright wall, a lens with a thin edge like a stone, small flat boxes, and finished meshes of the lens and the boxes seen from above and below. The limit for the small box goes from 80 to 98 %.
- **One existing test gets another scene.** It checks the message for a number of triangles that cannot be reached, and its scene only worked because many of its small balls faced the wrong way.
- **Accepted by the user: more hidden ground can turn over,** mostly under plants close above it, and the street loses about 0.3 points of what is seen from straight above.

**Not solved:** edges that run out to a knife's edge, and level plates thinner than 8 measures whose sides run along the axes of the scan. Both get much better, but part of them can still face inward. `design.md` has the numbers.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-meshing`: the requirement "The surface faces outward" covers thin objects and small flat boxes, says which thin shapes are still not certain, and names ground under plants among the ground that may face down.

## Impact

- Code: `src/lidar_to_3d/facing.py`. Tests: `tests/test_facing.py`, `tests/test_meshing.py`, `tests/shapes.py`. No new dependency, option or message.
- Time: deciding the side takes 39 s instead of 21 s on the thinned points of the church, out of about 222 s for meshing. Memory does not grow.
- Docs: `design-meshing.md` and `arc.md` of the arc. The parent session writes `docs/HANDOFF.md`.
