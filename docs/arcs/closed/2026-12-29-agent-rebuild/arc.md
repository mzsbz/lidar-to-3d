status: closed
opened: 2026-12-25
closed: 2026-12-29
amendments: 1
disposition: graduated

# Agent rebuild

An optional step after the current pipeline: an agent rebuilds a scanned building in Blender as a clean, good-looking asset, with the scan as its blueprint. The sample is the church. The thinking behind it, with the evidence and the alternatives that lost, is in [exploration.md](exploration.md).

One tower was built three times as a trial, and it worked: see [the tower test](2026-12-25-tower-test.md). The plan for the whole church is in [map.md](../../../architecture/church-rebuild.md). Its skeleton is built: the tools, the reviewed parts list and rough shapes of the church. So is the kit: the materials, the builders of repeated parts, and the tools for marks on the walls. The front and the towers are modelled with it. The user approved both on 2026-12-28 and chose 4300 K for the light of the late afternoon. The nave and the rear wing are modelled too, and so is the ground around the church, up to a clean edge where the scan ends. No region is a rough shape any more. The final look is built too: light, floor and cameras of the film pictures, and four colours. The user approved the finished church on 2026-12-29, and the arc is closed.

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
- Steps, forecourt and ground are built. The car, people, poles and signs are left out. (On 2026-12-28 the planned planting was dropped, see below.)
- The main door is closed, and there is no interior.
- Build scripts and checks are in the repository. Blender files and renders stay in `out/`.

2026-12-26, with the review of the parts list:

- The condition of the building is kept as it was captured, with its repair patches, peeled paint, stains and writing. It is copied in new materials, without the scan's own pictures.

The same day, with the design of the look:

- Late afternoon light for the film pictures, overcast light for judging colours, and six cameras with the front and the right side as the main shot.
- Repairs, large stains, cracks and writing are traced from the scan and filled with new material. What the left wall hides is invented to match the right one.
- The main door is white, with a tall diamond on each leaf. The user pointed out that the scan shows the leaves, swung inwards.

The same day, with the kit:

- The red wall is accepted in its second version. The sheet of samples and the changed entry 13 are approved, with cream spires and the white as it is. The details are in [design-look.md](design-look.md).
- **How the rest of the arc runs:** the user looks only at the finished front, with a choice between two or three warmths of light, and at the finished church. The session decides details from the scan and the agreed design and writes them down here in the arc, and it merges the arc's pull requests without asking once all checks on GitHub are green.

2026-12-27, with the front:

- What was invented on it, what stayed in doubt and what was decided in the user's place is listed in [2026-12-27-front.md](2026-12-27-front.md).

The same day, with the towers:

- Nobody asked the user anything. What was invented, in doubt and decided in their place is listed in [2026-12-27-towers.md](2026-12-27-towers.md).

The same day, with the plan of the nave:

- Nave and rear wing are built at the same time as the towers, by a second `modeller`, and before the user judges front and towers. This is the first [amendment of the map](../../../architecture/church-rebuild.md#amendments).
- Both regions are one change, `rebuild-nave`, and the back gets the full standard too.
- The full gates run only at the end of the change, and there are no questions in between.

2026-12-28, with the finished front and towers:

- **Both are approved**, and the late afternoon gets 4300 K in place of 3700, as recommended. The values are in [design-look.md](design-look.md#the-warmth-of-the-afternoon).

The same day, near the end of the nave:

- **The testing is cut.** The full gates run once, in the hook before the push, and what the last group had already shown is not run again. What was left out stands in the pull request of `rebuild-nave`.
- What was invented, in doubt and decided in the user's place is listed in [2026-12-28-nave.md](2026-12-28-nave.md).

The same day, with the plan of the surroundings:

- **The ground ends cleanly where the scan ends**, and nothing beyond it is made up. Whatever the scan shows only in part because it ends there is left out.
- **No trees.** The session decided in the user's place that the shrubs and the street stay out as well. The words and the details are in the [map](../../../architecture/church-rebuild.md#amendments).
- **The testing is cut here too:** "i think we're being overzealous with the testing". The whole church is checked once and built twice once, after the last round. No fault is built into it on purpose, and the full gates run only in the hook before the push.

2026-12-29, with the nine pictures of the finished church:

- **The church is approved.**
- **The rebuild gets a branch of its own**, `rebuild`, and leaves `main`: "move the rebuild into it's own branch." The README of `main` tells of it, and the README of the branch shows the results.

## Progress

- [x] Exploration written down
- [x] Tower test: one tower, built by Opus 5.6 with and without the full blueprint. The full blueprint won
- [x] The same tower at medium effort, to compare with xhigh. Faster, but with two visible faults
- [x] Open questions answered
- [x] Map
- [x] Skeleton: blueprint, parts list, volumes, assembly, checks (`rebuild-skeleton`, #49). The list has 214 entries, 193 to build and 21 left out, and the user approved it on 2026-12-26. The church is rough shapes with 3,372 triangles
- [x] Design sitting on the look: [design-look.md](design-look.md)
- [x] Kit: outlines of marks, 20 materials, six builders, samples, and film pictures in two lights (`rebuild-kit`, #54). The user approved it on 2026-12-26
- [x] Front (`rebuild-front`, #56): 36 entries of the list, 454,386 triangles. The check ends without an open failure; ten hidden thin surfaces fail with a written reason. The user approved it on 2026-12-28, with the towers. The list then had 215 entries, 192 to build and 23 left out: 14 and 37 turned out to be no things, and 215, the foot of the gable, is new
- [x] Towers (`rebuild-towers`, #58): 518,346 triangles, and 974,770 in the whole church. The check ends without an open failure; 17 things and 25 thin surfaces of the towers fail with a written reason. The questions about 50, 67, 72 and 215 are settled. The user approved them on 2026-12-28. The list then had 222 entries, 197 to build and 25 left out
- [x] Front and towers, judged by the user on 2026-12-28: approved, with 4300 K for the afternoon light, out of 3700, 4300 and 5000
- [x] Nave (`rebuild-nave`, #59): 1,185,064 triangles, median distance 0.12 cm
- [x] Rear wing (`rebuild-nave`, #59): 593,616 triangles, median distance 0.14 cm. The whole church has 2,752,428. The check ends without an open failure; 28 things of the two regions fail with a written reason. One build takes 109 s, and its limit of 90 s is not met. The list has 232 entries, 206 to build and 26 left out
- [x] Surroundings (`rebuild-surroundings`, #64): 517,366 triangles, of which 210,817 are grass, median distance 0.26 cm. The full check ends without an open failure and takes 18 min 21 s, and its limit of 15 min is not met. The list has 238 entries, 202 to build and 36 left out
- [x] Final look (`rebuild-final-look`, #72): the film floor is one plane, four of the nine film cameras have a sun of their own, the back is seen closer, four colours are nearer to the scan, and `film --large` draws 3840 by 2160 pixels. The shape of the church did not change, so it was not checked again
- [x] The finished church, judged by the user on 2026-12-29: approved

## How it ended

The whole church is built and approved. Its map graduated to [church-rebuild.md](../../../architecture/church-rebuild.md). Three things were pointed out to the user with the pictures, and they approved the church with them: the paving of small set stones, the side of the ground that looks up to 1.3 m high at the back, and the sun that stands in four different places.

Nothing is planned after this. Open problems are the issues with the label `rebuild`. How a change to this branch is made is in [HANDOFF.md](../../../HANDOFF.md).

What was invented, in doubt and decided on the towers is in [2026-12-27-towers.md](2026-12-27-towers.md). The limits of the checks were looked at again with the towers and with the nave, and they stay. Two are a problem (#67): one build of the church took 109 s of 90 s allowed, and the full check took 891 s of 900 s with rough ground and takes 1,101 s with the finished one. The numbers are in [design-blueprint-and-checks.md](design-blueprint-and-checks.md).

How the tools are used is in [rebuild/README.md](../../../../rebuild/README.md), and their rules are in [design-blueprint-and-checks.md](design-blueprint-and-checks.md). The scan's mesh does not have very thin things, such as a lightning conductor; `view --points` draws the scan's own points, which show them.

Settled with the towers:

- **The foot of the bell chambers (50) and of the curved gable (215)** is light blue, with a white upper edge.
- **Entry 72** is boards and squared timbers that lie loose on the bell beams, no wires.
- **The rear yoke of the right tower (67)** exists, and is not one of them.

Settled with the nave, all in `reasons.toml`:

- **The back of the gable (30)** still fails now that the roof stands, so its reason was written anew: hidden masonry, and points of the air that lie behind the wall just over the tiles.
- **The conductors and their clamps (73, 74, 75):** the reason for 75 and the one for 73 facing right are gone, because the side walls of the nave stand and both pass. The reasons for the distance of 73 and 74 no longer name that wall.

What was invented, in doubt and decided on the nave and the rear wing is in [2026-12-28-nave.md](2026-12-28-nave.md), and on the ground around the church in [2026-12-29-surroundings.md](2026-12-29-surroundings.md). How the points left to the final look ended is in [design-look.md](design-look.md#for-the-final-look).

What the experiment taught is in [post-mortem.md](post-mortem.md). It is still being written.
