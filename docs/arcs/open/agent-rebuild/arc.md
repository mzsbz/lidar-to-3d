status: filling
opened: 2026-12-25
map: map.md
amendments: 0

# Agent rebuild

An optional step after the current pipeline: an agent rebuilds a scanned building in Blender as a clean, good-looking asset, with the scan as its blueprint. The sample is the church. The thinking behind it, with the evidence and the alternatives that lost, is in [exploration.md](exploration.md).

One tower was built three times as a trial, and it worked: see [the tower test](2026-12-25-tower-test.md). The plan for the whole church is in [map.md](map.md). Its skeleton is built: the tools, the reviewed parts list and rough shapes of the church. No region is modelled yet, and there are no materials.

## What the user decided

2026-12-25:

- It is an optional step after the current pipeline, which keeps giving its faithful model.
- The goal is a clean, good-looking asset, not a faithful record of the church. The question is how far this can be pushed.
- Cinematic quality comes first. A real-time version was planned for later, and has since been left out of this arc (see below).
- An agent models the church in Blender. The interest comes from what people show of Opus 5.6 and GPT-6.3 Astra.
- The agent is Opus 5.6 in Claude Code, on the user's subscription. Nothing calls a model's API, so the program needs no key and no model of its own.
- The pipeline's mesh, texture and clouds are the blueprint. No scanned triangle and no scanned texture ends up in the asset.

After the tower test, the same day:

- The arc goes on, with the full blueprint and the distance tool.
- Every part is marked as seen, partly seen or invented.
- Small objects are checked one by one, not only by the distance over the whole.
- The look comes next: walls with believable wear.
- The arc is about the church only.
- The arc is about cinematic quality only. A real-time version, and baking materials for it, are out of scope.
- Everything is kept for now: scripts, Blender files and renders.
- Pictures may go to Anthropic through Claude Code. The user has opted out of training. For the church this hardly matters, because its scan is public; it is worth another look before anyone else's private scan is used.

With the map, the same day:

- The church is built at `xhigh`, after its small things are listed, and thinly scanned surfaces are checked on their own.
- The front is built first, and the user judges it before the rest is built.
- Real colours and believable wear, without the grey repair patches. (Changed on 2026-12-26, see below.)
- Steps, forecourt, ground and new trees are built. The car, people, poles and signs are left out.
- The main door is closed, and there is no interior.
- Build scripts and checks are in the repository. Blender files and renders stay in `out/`.

2026-12-26, with the review of the parts list:

- The condition of the building is kept as it was captured, with its repair patches, peeled paint, stains and writing. It is copied in new materials, without the scan's own pictures.

The same day, with the design of the look:

- Late afternoon light for the film pictures, overcast light for judging colours, and six cameras with the front and the right side as the main shot.
- Repairs, large stains, cracks and writing are traced from the scan and filled with new material. What the left wall hides is invented to match the right one.
- The main door is white, with a tall diamond on each leaf. The user pointed out that the scan shows the leaves, swung inwards.

## Progress

- [x] Exploration written down
- [x] Tower test: one tower, built by Opus 5.6 with and without the full blueprint. The full blueprint won
- [x] The same tower at medium effort, to compare with xhigh. Faster, but with two visible faults
- [x] Open questions answered
- [x] Map
- [x] Skeleton: blueprint, parts list, volumes, assembly, checks (`rebuild-skeleton`, #49). The list has 214 entries, 193 to build and 21 left out, and the user approved it on 2026-12-26. The church is rough shapes with 3,372 triangles
- [x] Design sitting on the look: [design-look.md](design-look.md)
- [ ] Kit
- [ ] Front and towers, judged by the user
- [ ] Nave
- [ ] Rear wing
- [ ] Surroundings
- [ ] Final look, judged by the user

## Next step

1. **The kit**, built from [design-look.md](design-look.md). It begins with a piece of the red wall, which the user has to accept before a large wall is built. The kit also corrects entry 13 of the parts list, the leaves of the main door.
2. **The front**, which the user judges before the rest is built. The limits of the checks are looked at again then.

How the tools are used is in [rebuild/README.md](../../../../rebuild/README.md), and their rules are in [design-blueprint-and-checks.md](design-blueprint-and-checks.md). The close views of the scan do not show very thin things, such as a lightning conductor; until #50 is done, look for those in sections, which hold the scan's own points.

To settle when the towers are built: entry 72, "Bent wires on the bell beams", may be bent sheets or boards. The scan's points show surfaces 15 to 30 cm wide there. The rear yoke of the right tower (67) may be one of them.
