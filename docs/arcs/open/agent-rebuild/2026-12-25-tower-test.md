# The tower test: does the scan beat pictures?

Run on 2026-12-25, as planned in [exploration.md](exploration.md#the-first-experiment-one-tower). It was a throwaway trial outside the program. **Result: the full blueprint won**, both by the user's eye and by distance to the scan. A third run at medium effort took about half the time, but got two details wrong that the user noticed. The arc goes on.

## What was run

Opus 5.6 in Claude Code, at the effort level `xhigh`, built the church's left tower (27.4 m) twice from nothing, one run after the other. Both got the same brief, Blender version, limit of 10 rounds and fixed light and cameras.

| | Run 1 | Run 2 |
| --- | --- | --- |
| Input | 12 pictures of today's model | The same, plus straight-on views, sections and profiles, the scan's mesh and points, and a tool that measures the distance to the scan |
| Rounds | 8 | 6 |
| Time | 39 min | 35 min |
| Tokens written, from the logs | about 153,000 | about 152,000 |
| Named parts | 108 | 121 |
| Triangles | 818,044 | 960,532 |

Both models build again from their scripts with the same parts, triangles and dimensions, and neither contains an image. The logs show no access to files of the other run.

## Result

**The user's choice.** The user first saw pictures marked A and B, without knowing which run made them, and found run 2 better. After the reveal they opened the Blender files and still found run 2 better.

**Distance from the scan's points to the model.** "Best fit" first slides and turns the whole model to where it fits best. It is the fairer comparison, because run 1 had to guess where the tower's axis is.

| | Run 1 | Run 2 |
| --- | --- | --- |
| Median, as built | 5.0 cm | 0.7 cm |
| Median, best fit | 1.6 cm | 0.6 cm |
| Points within 2 cm, best fit | 58 % | 90 % |
| Median on the big cornice, best fit | 4.0 cm | 0.4 cm |

**The bells.** The user asked whether run 1 had invented its bell. The scan has two bells, and scraps that may be a small third. Run 1 built one, 1.42 m in front of the axis where the scan has it at about 0.95 m; up to about 23 cm of that may come from the offset of its whole tower. Run 2 built both, and its front bell is where the scan has it. Both runs invented details of the bells, and said so in their notes.

## Medium effort against xhigh

The user asked for this comparison afterwards. Run 3 got the same folder, brief and prompt as run 2; only the effort level was `medium`. It passed the same checks: a fresh build gave the same parts, triangles and dimensions, there are no images in it, and its log shows no access outside its folder.

| | Run 2, xhigh | Run 3, medium |
| --- | --- | --- |
| Rounds | 6 | 6 |
| Time | 35 min | 19 min |
| Tokens written, from the logs | about 152,000 | about 86,000 |
| Named parts | 121 | 161 |
| Triangles | 960,532 | 493,292 |
| Median, best fit | 0.6 cm | 0.7 cm |
| Points within 2 cm, best fit | 90 % | 86 % |
| Median on the big cornice, best fit | 0.4 cm | 0.8 cm |

The pictures were again marked with letters, but the user had seen run 2 before and could have recognised it. The user named two faults, both in run 3:

- **The lightning conductor is missing.** The scan shows it, on the back of the belfry. Run 2 built it. Run 3 left it out and did not say so.
- **The ledge around the foot of the belfry looks implausible.** It curves up towards the wall. The scan has few points there, but on the front and the left they agree on an almost flat slope. Five centimetres or so from the wall, run 3 is about 13 to 14 cm too high and run 2 about 1 to 3 cm. ("Ledge" was taken to mean this one.)

The distance over the whole tower was almost the same for both runs and showed neither fault.

## What it does not show

- **One run each is a hint, not proof.**
- **Which part of the blueprint helped is unknown.** Run 2 had the drawings, the scan's geometry and the distance tool, all at once.
- **The distance goes one way only**, from the scan to the model. It does not notice parts that the scan does not have.
- **Real photos were not tried.** The pictures were renders of today's model, with its holes.
- **The share of the subscription's limits is unknown**, although the plan asked for it. The logs count tokens, not that share.

## What follows for the map

The user agreed to these four on 2026-12-25:

1. **The whole church is built with the full blueprint and the distance tool.**
2. **Every part says whether the scan shows it:** seen, partly seen or invented. The mark belongs on the part itself. A look at the finished tower could not tell whether the bell was real.
3. **Small objects are checked one by one.** The distance over a whole tower hardly notices a missing bell.
4. **The look comes next.** No tower is cinematic yet: large walls are too clean and even, and the wear is spread too evenly.

The materials exist only inside Blender. They would have to be baked for a GLB or a game engine, which is outside this arc since the user limited it to cinematic use.

Run 3 adds three proposals, not yet decided:

- **Build with `xhigh`.** It cost 16 more minutes on a tower and avoided two visible faults.
- **List the small things before modelling:** everything the scan shows, such as the conductor and both bells, ticked off at the end.
- **Check thinly scanned surfaces on their own**, above all those that face up. Few points there means that an error hardly moves the distance over the whole.

## Where the files are

In `out/tower-test/` on the user's computer. Git ignores that folder, so the pictures, the Blender files, the scripts and the measuring tools are not in the repository.
