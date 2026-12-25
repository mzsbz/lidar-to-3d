Tracking issue for change `rebuild-skeleton`, part of the `agent-rebuild` arc.

## Summary

The church can't be rebuilt in Blender yet, because the groundwork is missing: one blueprint of the whole church, a list of everything the scan shows, the rough shapes, and checks that find mistakes. For the trial with one tower, all of this was made by hand and thrown away. After this change, a command builds a rough church from nothing, checks it against the scan, and makes a page on which the user reviews the list and the result.

## Problem

The tools of the tower test live in `out/tower-test/`, which git ignores. They only know one tower. Their distance check missed a lightning conductor that was left out and a ledge about 13 cm too high near the wall, both of which the user saw at once.

The structure is in `docs/arcs/open/agent-rebuild/map.md`, the rules are in `design-blueprint-and-checks.md` next to it.

## Proposal

- A folder `rebuild/` outside the installed package, with commands that make the blueprint, draw any view or section, build the church, check it and write the review page.
- In git: the church's coordinate system, the parts list, the shared dimensions and rough shapes, and written reasons for what fails a check.
- Four checks: the parts list ticked off, the distance to the scan, thinly scanned surfaces on their own, and pictures of scan and rebuild from the same cameras.
- An agent definition for modelling at `xhigh`, which writes the parts list and the rough shapes. The tools are built by `apply`.
- Lint, types and tests cover the new folder. Tests use a small generated house, so CI needs neither the scan nor Blender.

## Consequences

- The `lidar-to-3d` command and the installed package stay as they are.
- Nothing is modelled in detail until the user has reviewed the parts list. The build refuses it.
- It is a large change. It stays one, with the tools and the church's content in separate commits.
- The five regions of the church are empty and shown as rough shapes. Their checks report numbers and don't fail.
- The blueprint takes about 3 GB in `out/church/`.
- On the better tower of the trial, about a fifth of the thinly scanned surfaces failed the check. Only those of five squares (20 cm each) or more need a fix or a written reason. The smaller ones are listed. The limits are looked at again after the front is built.
