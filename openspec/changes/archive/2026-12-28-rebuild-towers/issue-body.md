Tracking issue for change `rebuild-towers`, part of the `agent-rebuild` arc.

## Summary

The front of the church is modelled, and next to it stand two rough grey towers. This change models both towers in Blender from the scan, to the same standard: shafts with their panels and round windows, cornices, bell chambers with bells and beams, gables, spires, rods and lightning conductors. When it is done, the user sees front and towers together, judges them and chooses the warmth of the afternoon light.

## Problem

- The arc goes on only if the user finds the front good enough. Today it does not pass for a photo, mainly because of its bare neighbours.
- The two towers are not twins. Every wall leans in its own way, and the right side of the right tower leans outwards by almost 2 cm for each metre up. A copy of one tower would be wrong on the other side.
- Thin irons are missing in the scan's mesh, and today only the mesh can be looked at (#50).
- The check has one distance for the whole region. Both spires together are 0.8 % of the towers' points, so a spire that is 10 cm too low or turned would pass.
- Some things are still in doubt: the bent things on the bell beams, one yoke, and the colour of a low band that the towers share with the front.

## Proposal

- **Both towers are built**, 42 entries of the parts list, each tower with its own measured numbers and both with the same scripts.
- **`view --points`** draws the scan's own points, so that wires and clamps can be found. Places without points are magenta, because a white gap looks like a white wire.
- **Every thing gets its own distance to the scan**, with a median of at most 1 cm. Tried on the scan's points, this finds a spire that is too low, turned or copied from the other tower.
- **The kit gains** light panes in round windows and crumbled lime on cornices.
- **The work goes by height:** tools first, then large shapes, shafts, bell chambers, spires and irons, marks, and up to six rounds of comparing pictures with the scan. `modeller` builds, `apply` makes the tools and checks the whole at the end, also with five faults that are built in on purpose.
- **At the end** the three warmths of light are drawn again, and the review page shows every changed entry as a card.

## Consequences

- The user is not asked anything until front and towers are finished. What was decided in their place is written down in the arc.
- Both towers may have 700,000 triangles and the whole church 1.2 million. A full check stays below 15 minutes and 10 GB, and nothing needs a graphics card.
- The new limit also holds for the front. There one thing needs a reason: the left leaf of the main door, which stood open in the scan and is built closed.
- The light, the cameras and the approved look of the kit do not change. The nave and the ground stay rough.
- #50 is done with this change and is closed by hand after the merge.
- CI has neither Blender nor the scan. How the towers look and how near they are to the scan is proven only on the user's machine.
