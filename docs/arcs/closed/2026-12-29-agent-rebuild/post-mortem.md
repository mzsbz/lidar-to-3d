# Post-mortem of the rebuild

The rebuild was an experiment. This file says what it taught. **These are findings, not working rules**: nothing here tells an agent what to do.

It is based on the logs of all sessions and agents, the answers on the review page and the records of this arc. Parts 1 to 4 are written. The questions still open are at the end.

## In short

1. **The user caught eight wrong readings of the scan**, and no check had caught any of them. All eight concerned what a thing *is*, not where it is.
2. **All eight were corrected before the part was built in detail.** After that, the user named no fault in the built church.
3. **At least three of the eight could be settled from the raw points of the scan.** They had been read from pictures or from the smoothed surface.
4. **Small checks found nearly all faults, large repeated ones almost none.**
5. **Only 6 to 8 of the 102 agent hours went into things that were dropped or no longer used.** Drafts cost more than that, but they are also how the quality came about.
6. **The first estimate was too low by a factor of 15 or more**, because a quick trial was taken as the measure for careful work. Once one real step was finished, the estimates were good.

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

## 3. What was thrown away

**Little was built and then dropped. Much more was written again until it fitted.**

### Built or planned, then dropped

| What | Agent hours, about | Why it was dropped |
| --- | --- | --- |
| The land beyond the scan and the trees: a trial tree, a trial of the horizon, two new versions of the plan, the first scripts for growing trees | 2 to 3 | The user did not want them |
| The first review page, replaced after two and a half hours | 2.5 | One long page was hard to use on a phone |
| Keeping the review page up to date after 26 December | 2 | It was not dropped, but the user no longer reviewed on it |
| **Together** | **6 to 8 of 102** | |

Trial towers 1 and 3 took about 2.5 hours more. No part of them was meant for the church: they were there to compare, and they decided how the church was built. The start of run 3 was stopped once and made again. Whether scripts of tower 2 were taken over is not recorded; the plan allowed it for the left tower.

### Written again

| Kind of file | Lines committed | Later removed or replaced |
| --- | --- | --- |
| Model of the church and its kit | 36,206 | 12 % |
| Outlines of the marks on walls and ground | 19,737 | 7 % |
| Parts list | 3,754 | 24 % |
| Review page and its tests | 5,209 | 10 % |
| Other tools | 8,555 | 8 % |
| Other tests | 12,548 | 3 % |

Most of the rewriting happened before a commit and does not show here. For the model, the agents wrote up to 60,600 lines, and 32,000 are in the finished church. So **up to half of the model's code was a draft**. That is an upper limit, because a file written anew as a whole is partly counted twice.

- **The parts list changed the most.** It was written from pictures first and corrected each time a part was measured properly.
- **Paint and wear were redone more often than shapes.** The file for the plaster and the one for the tones of the nave's right wall are among the most rewritten. The red wall was accepted in its second version.
- **Drafts are not simply waste.** Making a wall, looking at it and correcting it is how the quality came about. What the logs cannot say is which rounds a viewer would notice.

### What stands out

- **Late questions cost more than wrong work.** The land and the trees were a matter of taste, and a single question before planning would have saved most of those hours. The agents asked about small things in the first days and, after the user complained about that, decided this large one alone.
- **The trial before the church paid off.** For about four hours it settled the method, and nothing large was built in a wrong way afterwards.
- **Repeated tests cost more than dropped work:** an estimated 8 to 12 hours, see part 2.

## 4. Why the plan was so far off

On 25 December the map guessed **4 to 6 agent hours** for everything after the skeleton. It took **about 90**.

### What went wrong with the guess

The guess took the time of one trial tower, 35 minutes, and assumed that each step would take about as long. The two real towers took 18.4 hours, so 9.2 each, about 16 times as long:

| | Trial tower | One real tower |
| --- | --- | --- |
| Building, measuring and looking | 0.6 h | 5.0 h |
| Automatic tests and checks | none | 3.7 h |
| Plan, records, pull request | none | 0.5 h |

1. **The largest reason is the work itself, not the testing.** Without any tests a real tower still took about 8 times as long as the trial. The trial was asked for a convincing tower. The church was asked for every listed thing, in the right place, with the real stains, cracks and patches traced from the scan. That higher standard was decided after the trial, and the guess was not made anew.
2. **The guess left out everything around the building:** tools, tests, checks, plans and pull requests. For the towers that was close to half of the time.
3. **The steps were taken as equal.** The nave and the rear wing took 36 hours, three times the front.
4. **It rested on one example**, and the map said so: "a rough guess from a single comparison".

### Nobody corrected it

The wrong number stood for about 41 hours. By then the skeleton, the kit and the front had taken some 29 agent hours, and each of these steps alone had taken longer than the guess for the whole rest. It was corrected only when the user asked: "this seems to be taking waaaay longer then expected".

### Later estimates were good

| Estimate | Given on | What happened |
| --- | --- | --- |
| Church finished in 2 to 3 days, then 1.5 to 2 with a second agent | 27 Dec., after the front | about 2 days |
| Front and towers the same evening | 27 Dec. | some hours late |
| Church merged after 8 to 10 more hours | 28 Dec. | a bit under 10 |
| Ground: 22 hours, 14 without the land and the trees, 12 with less testing | 28 Dec. | 14.2 with its plan and with what was dropped |
| Final look in 3 to 4 hours | 28 Dec. | a bit under 3 |

What had changed is that they rested on finished steps of the same work. The first real step was enough to estimate well; the trial was not.

## Still open

5. Was the highest effort worth it? There is only one tower to compare.
