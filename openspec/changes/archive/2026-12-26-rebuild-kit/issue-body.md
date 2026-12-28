Tracking issue for change `rebuild-kit`, part of the `agent-rebuild` arc.

## Summary

The rebuilt church is still rough grey shapes. This change makes the materials it will be built from, and the parts that repeat, such as windows, balconies and doors. It begins with the hardest one: a piece of the worn red wall, with every repair where the scan shows it. The user looks at that piece beside the scan and has to accept it before any other wall is made. At the end one sheet of pictures shows everything in two kinds of light.

## Problem

- Without shared materials and builders, every part of the church would get its own red wall and its own window.
- The first try of the red wall was throwaway code. Its repairs were too even, its edges too clean, and the wall had too few colours.
- That try read the repairs from picture files, and the build refuses every picture, so that nothing of the scan can end up in the church.
- Entry 13 of the parts list calls the leaves of the main door invented, but the scan shows them.

The look was settled in `docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md`.

## Proposal

- Repairs, faded areas, stains, cracks and writing are recorded as measured outlines in text files. One command proposes them from the scan, another shows them over it, and the modeller decides.
- The outlines are stored on the wall's own shape, where the material reads them. No picture is involved.
- The rule that region scripts load no files is reworded openly: they still open none, and the build hands them the outlines.
- The kit has the materials, and builders for window, round window, balcony, door, moulding and tiled roof.
- One command draws the church in late afternoon and overcast light from six film cameras. Another draws samples of everything in the kit.
- Entry 13 becomes *partly seen*.

## Consequences

- The work stops until the user has judged the red wall. Only the builders and the materials that are no plaster go on meanwhile.
- The user's approval of the parts list keeps its day. The page shows them the one changed entry and asks again.
- Only the sample piece is traced. The other walls are traced when their region is built.
- The eight pictures that compare scan and church do not change.
- Whether something looks right is judged in pictures and not by tests. CI has no Blender, so it checks only the tools around it.
- The `lidar-to-3d` command and the installed package stay as they are. There is no baking and no real-time version, and no GPU is needed.
