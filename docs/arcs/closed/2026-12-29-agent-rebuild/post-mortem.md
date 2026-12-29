# Post-mortem of the rebuild

The rebuild was an experiment. This file says what it taught. **These are findings, not working rules**: nothing here tells an agent what to do.

It is based on the logs of all sessions and agents, the answers on the review page and the records of this arc. Parts 1 and 2 are written. The questions still open are at the end.

## In short

1. **The user caught eight wrong readings of the scan**, and no check had caught any of them. All eight concerned what a thing *is*, not where it is.
2. **All eight were corrected before the part was built in detail.** After that, the user named no fault in the built church.
3. **At least three of the eight could be settled from the raw points of the scan.** They had been read from pictures or from the smoothed surface.
4. **Small checks found nearly all faults, large repeated ones almost none.**

## 1. What the user had to catch

### Wrong readings of the scan

| What the agents said | What it is | Did the agents ask about it? |
| --- | --- | --- |
| A wrong year on the sign over the door | 1856 | no |
| The main door stands open, so its leaves are invented; dark red-brown wood | White leaves with a tall diamond, in the scan, swung inwards | no |
| A fine mesh in the railings | Thin bars, about 3 cm apart | no |
| Cracks and a loose stone in the platform | Only cracks | no |
| A dark run on the blue band | A ridge with dust, and stains below it | no |
| Strips of mortar over the lightning conductors | The conductor runs in front of the wall; the grey strip beside it is a flat mark | yes, with a wrong recommendation |
| Rain pipes inside the nave walls | Paint that has peeled off | yes, with a wrong recommendation |
| A small fitting under the sign, to be built as a lamp | Taken by the user for a part of the inside, so left out | yes, with a wrong recommendation |

The wrong year stood only in a message, not in a file of the project.

**Why no check caught them.** The check against the scan measures distances. A mesh and a row of thin bars lie in the same place, and so do a rain pipe under plaster and a stripe of peeled paint. The checks can say that something is off by 3 cm. They cannot say that it has the wrong name.

**Where the truth was.** For the door, the railings and the conductors, the raw points showed the right answer as soon as somebody looked. The first reading came from pictures and from the surface made out of the points, which loses thin things. The year was misread from a picture of the whole front and was clear in a close one.

**What the agents knew about their doubts.** They asked 15 questions. In nine the user took the recommendation, in three they corrected the reading, and in three they decided otherwise. The other five wrong readings were not marked as doubtful at all. An agent's own doubt is therefore a useful sign, but not a sufficient one.

### Faults in the trials of the tower

- **A missing lightning conductor** and **a ledge that curved up towards the wall**, both in the run with medium effort. The distance over the whole tower was almost the same as in the better run and showed neither.
- **A doubtful bell.** The user asked whether one run had made it up. The scan does have bells, but that run put its bell in the wrong place.

### Things nobody had asked for

| What the agents planned | What the user said |
| --- | --- |
| To continue the lightning conductors down to the ground | "Defer to scans" |
| To continue the land beyond the scan, behind groups of new trees | "dont extend the land" |
| To rebuild the trees that the scan shows whole | "lets drop all the trees" |

The pattern is the same in the first two: where the scan ended, the agents filled the gap with something plausible, and the user preferred a clean end. The first answer came on 25 December, and the plan of the land made the same choice again three days later.

### How the work was run

| What the user said | What was behind it |
| --- | --- |
| The review page has too much scrolling on a phone | It showed everything at once. It became one card at a time with a button for each answer |
| "I'm doing too much micromanagement." | Samples, colours and entries of the list were brought one by one |
| "this seems to be taking waaaay longer then expected" | The first estimate was far too low, and the full tests ran after each group |
| "It doesn't look like this is using too much of the computer's resources" | One agent worked at a time, although two regions could be built side by side |
| "i think we're being overzealous with the testing" | The tests had been cut the day before, but not enough |

The user raised the time and the testing on two days in a row. The agents had the numbers and could have raised both themselves.

### What worked

- **The list of parts before building.** It made wrong names cheap: correcting one changed a line, not a model.
- **One card per question, with a picture.** The user answered 15 questions and marked 30 more things in under half an hour. The 43 changes took under 40 minutes.
- **Showing plans with a trial picture.** The land and the trees were dropped before any of them was built for the church.

### What this does not show

- After 26 December the user looked only at a few pictures, by agreement. Faults that nobody noticed are not counted here.
- Whether a second agent, asked only "what is this thing?" with the raw points at hand, would have caught the eight was not tried.

## 2. What the tests and checks found

Counted from the logs of all agents until the final look was merged. Only runs whose result is known are counted.

| Run | Runs | What they found |
| --- | --- | --- |
| Small test runs while writing code | about 580 | 290 failed, mostly on purpose or on code still being written; about 40 times a test that already existed failed unplanned |
| Lint and types | 566 | 191 times something, nearly always trivial |
| Check of one region against the scan | 104 | 34 times something new, 39 times only what was already known, 25 times nothing; 6 failed without details in the log |
| Check of the whole church | 26 | twice something new, 23 times nothing; one failed without details |
| All project checks, started by agents | about 32 | twice a test |
| All project checks, before each push | 8 | nothing |
| Building twice and comparing | about 80 | never a difference |

- **Both failures of all project checks** were tests that still expected the old state after a wanted change.
- **Both finds of the whole check** were undersides that nobody can see. Each got a written reason, and nothing was rebuilt.
- **The first check of a region finds the most.** Later ones often repeat what is known.
- **A run that finds nothing is still proof**, which this count does not show. Building twice guards against random values that nobody fixed.
- **Planned and unplanned failures were told apart by simple rules** and by reading the list, so "about 40" is an estimate.

By a rough estimate, fewer repeats of the last four kinds and of the region check would have saved 8 to 12 of the 102 agent hours. Where the hours went is in the [README](../../../../README.md#what-it-took).

## Still open

3. How much work was thrown away?
4. Why was the plan so far off? The map guessed 4 to 6 hours of building.
5. Was the highest effort worth it? There is only one tower to compare.
