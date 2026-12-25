# Design: blueprint and checks

The rules of the blueprint, the parts list, the checks and the page on which the user reviews them. Settled with the user on 2026-12-25. How the code does it belongs to the change that builds it. The structure is in [map.md](map.md).

## Where the church stands

**Height zero is the forecourt at the foot of the steps**, not the platform in front of the door. The map puts the origin on the ground, and the tower of the trial stood at the same height. The rest of the frame is in [map.md](map.md#kinds-of-thing).

## The parts list

1. **It names everything the scan shows**, small things included. It is written before a region is modelled, and ticked off afterwards.
2. **Each entry has** a number, a name, its region, *build* or *leave out*, how clearly the scan shows it (*seen*, *partly seen* or *invented*), and where it is. Repeated things, such as the side windows, are one entry with a count.
3. **Numbers never change or get reused**, so that the user can say "12 is wrong".
4. **Left-out things are on the list too**, such as the car, so that the user can see that they were not overlooked.
5. **The user looks for what is missing or wrong.** Nothing is modelled in detail before that.

## What the user reviews

1. **One web page**, made by a command, with its pictures beside it. It opens from disk without a server and without the internet, and works on a phone.
2. **It shows** straight-on pictures of the church with the numbers marked on them, the parts list as a table, the scan and the rebuild side by side in the same view, and the result of the checks with every exception and its reason.
3. **The same files can be published as a private artifact**, on which the user can leave comments. Claude does that in a session; the program never sends anything anywhere. The church's scan is public. The page credits its makers.
4. **The Blender file** is there for a closer look.

## When a surface counts as thinly scanned

The surface is divided into squares of 20 cm, and the points of the scan at full detail are counted in each:

| Points in the square | How it is treated |
| --- | --- |
| 100 or more | Trusted: distance to the nearest surface |
| 20 to 99 | Thin: distance measured in the direction the surface faces, so straight up and down for a ledge |
| Under 20 | Not measured. The part is *partly seen* or *invented*, and is shown to the user |

## When something has to be fixed

| What | Limit |
| --- | --- |
| Each region | Median distance at most 1 cm, and at least 85 % of the points within 2 cm |
| Each thin surface of five squares or more | At most half of its squares more than 3 cm off |
| Each entry of the parts list to be built | It is there, in the right place, as often as the list says |

**A thin surface** is made of the thin squares of one entry that face the same way. One of fewer than five squares is listed with its result, but does not have to be fixed or explained.

**The right place** means that the middle of the thing is at most 10 cm from the middle of its place on the list, along each axis. Each side's length may differ by 10 cm or 10 %, whichever is more. A single entry may allow more, such as a new tree.

**What fails is fixed or gets a written reason**, such as a hole or a tree in the scan. The user sees the reasons. The rough shapes of the skeleton are not expected to meet these limits; the checks run on them and report.

## Where the numbers come from

Measured on 2026-12-25 on the towers of [the tower test](2026-12-25-tower-test.md), with 7.4 million points.

- **The limits for regions:** both towers built with the blueprint pass, with medians of 0.6 and 0.7 cm at best fit and 90 and 86 % within 2 cm. The tower built from pictures alone fails, with 1.6 cm and 58 %.
- **100 points:** on the better tower, 336 of 3,200 squares with 20 to 99 points were more than 5 cm off, but only 26 of 7,098 squares with 100 or more.
- **The direction matters.** On the ledge at the foot of the belfry, the distance to the nearest surface hardly told the good ledge from the bad one: a median of 1.7 against 2.1 cm. Measured straight up and down, 37 of 119 squares of the good one were more than 3 cm off, and 117 of 119 of the bad one.
- **10 cm for the right place:** a bell of the trial hung about 47 cm too far forward. Up to 23 cm of that may come from its whole tower, so at least 24 cm were its own error, and 10 cm catches that too. Less would be hard to keep, because the scan's edges are ragged and the places on the list are measured on them. How ragged was not measured, so 10 cm is a judgment.

**One tower is a small basis.** The limits are looked at again after the front is built.

## Played through

| Case | Result |
| --- | --- |
| The lightning conductor is left out | The parts list reports it missing. The distance would not |
| A ledge curves up towards the wall | The thin surface fails: 98 % of its squares are off |
| A bell hangs half a metre too far forward | It is there, but not in the right place |
| A tree hides part of a side wall | Too few points or points of the tree. The exception is listed with that reason |
| The agent invents a mortar joint | Marked *invented* and shown to the user |
| The scan has a hole in the roof | Not measured. The roof is *partly seen* there |
| A side window is forgotten | The count is wrong, so the entry fails |

## Left to other sittings

- **Look:** materials, wear, light and cameras of the fixed pictures.
- **Each region:** what is invented where the scan shows nothing.

## Entries

**2026-12-25, from planning the skeleton.** Agreed with the user.

- **Only thin surfaces of five squares or more have to be fixed or explained.** Before, every one had to. On the better tower of the trial 79 of 382 thin surfaces failed, but only 25 of the 116 with five squares or more. The small ones would have asked for many reasons that say little about the church. They stay in the report and on the page, so that nothing is hidden. How many of the failures are real mistakes was not examined.
- **The right place is 10 cm along each axis**, and single entries may allow more. Before, there was no number. The limit for the length of the sides was added by the plan and was not put to the user separately.
- **Height zero is the forecourt at the foot of the steps.** Before, the map only said "on the ground".

**2026-12-26, from the user's review.** The page changed, the checks did not.

- **The page shows one step at a time.** The first one was a single long document, in which the user could not find their way.
- **It asks and keeps the answers.** An entry can have a question with a recommendation, and entries, regions and the whole list can be judged on the page. Before, the user was to leave comments on the artifact.
- **After a correction it begins with what changed**, so that the user does not go through the whole list again.
