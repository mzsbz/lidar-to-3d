Tracking issue for change `rebuild-front`, part of the `agent-rebuild` arc.

## Summary

The rebuilt church has materials and repeated parts, but its front is still rough grey shapes. This change models the front from the scan: the wall between the towers with its cornice, the curved gable with the clock and the cross, three windows with balconies, the closed main door, the platform and the steps. The cracks, stains and smears that the scan shows are traced and copied. At the end the front should look like a photo at first sight in three film pictures, or the report says exactly what prevents it. The towers follow in a change of their own, and then the user judges both together.

## Problem

- The 37 things of the front on the parts list are not built.
- The marks on its walls, the platform and the steps are not traced.
- The shared dimensions were only good enough for rough shapes. The front wall is not flat: a flat one would miss the scan by more than the checks allow.
- In the late afternoon light the blue turns greyish purple and the white turns beige.
- The film pictures cut off the right spire and the lower steps.
- A check of the whole church takes 7 minutes, too long for working in rounds.
- The limits of the checks were set on a single tower.

## Proposal

- The big shapes come first and are checked against the scan. Gable, door and windows, steps and railings, and marks follow, each with a commit and pictures.
- The dimensions where the front meets the towers and the nave are corrected in the one place that all parts share.
- Cement learns to show marks, and a stain can run sideways, as the smears beside the door do.
- One part of the church can be checked alone.
- The warmth of the afternoon becomes one number. Three candidates, 3700, 4300 and 5000 kelvin, are drawn for the user, who chooses after the towers. Direction and height of the sun stay.
- The scan can be drawn from the film cameras, so that both can be laid side by side.
- The limits of the checks are looked at again. Four faults that are built in on purpose have to be found.

## Consequences

- The work does not stop for the user. Doubtful marks are decided by whoever models, recorded as *partly seen* or *invented* and listed in the report. Two rules of the arc's documents are changed for that.
- The towers, the nave and the ground stay rough beside the finished front.
- The front may have at most 500,000 triangles, and a build may take at most a minute. No GPU is needed.
- CI has neither Blender nor the scan. Its green says nothing about the look or the distance to the scan.
- Views that show the scan's own points stay an issue of their own (#50).
- The `lidar-to-3d` command and the installed package stay as they are.
