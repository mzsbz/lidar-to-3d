# Post-mortem of the rebuild

The rebuild was an experiment. This file says what it taught. **These are findings, not working rules**: nothing here tells an agent what to do.

It is based on the logs of all sessions and agents, the answers on the review page and the records of this arc. Three experiments that followed from it, with their results, are at the end.

## In short

1. **The user caught eight wrong readings of the scan**, and no check had caught any of them. All eight concerned what a thing *is*, not where it is.
2. **All eight were corrected before the part was built in detail.** After that, the user named no fault in the built church.
3. **At least three of the eight could be settled from the raw points of the scan.** They had been read from pictures or from the smoothed surface.
4. **Small checks found nearly all faults, large repeated ones almost none.**
5. **Only 6 to 8 of the 102 agent hours went into things that were dropped or no longer used.** Drafts cost more than that, but they are also how the quality came about.
6. **The first estimate was too low by a factor of 15 or more**, because a quick trial was taken as the measure for careful work. Once one real step was finished, the estimates were good.
7. **The highest effort was probably worth it for modelling**, but the evidence is one tower each, and it did not prevent wrong readings.
8. **Added on 2 January 2027: a tower built again in a changed way took about a fifth of the time**, and the user liked it better than the first one. See [the result](#result-of-the-two-towers).
9. **Added the same day: making the parts list and the materials anew cost one tower about half an hour**, but the user still preferred the tower with the finished materials. See [the result](#result-of-the-tower-from-nothing).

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
- Whether a second agent, asked only "what is this thing?" with the raw points at hand, would have caught the eight was tried later. See [the naming test](#result-of-the-naming-test).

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

Trial towers 1 and 3 took about one hour more. No part of them was meant for the church: they were there to compare, and they decided how the church was built. The start of run 3 was stopped once and made again. Whether scripts of tower 2 were taken over is not recorded; the plan allowed it for the left tower.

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

- **One important question was not asked.** The land and the trees were a matter of taste, and a single question before planning would have saved most of those hours. The agents asked about small things in the first days and, after the user complained about that, decided this large one alone.
- **The trial before the church paid off.** In about an hour and a half of work it settled the method, and nothing large was built in a wrong way afterwards.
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

1. **The largest reason is the work itself, not the testing.** Without any tests a real tower still took about 8 times as long as the trial. The trial was asked for a convincing tower. The church was asked for every listed thing, in the right place, with the real stains, cracks and patches traced from the scan. Part of that higher standard, the real condition of the walls, was decided only after the guess, and the guess was not made anew.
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

## 5. Was the highest effort worth it?

**Probably for judging and modelling, but one tower at each setting does not prove it.** The same tower was built with the same brief at two settings:

| | `xhigh` | `medium` |
| --- | --- | --- |
| Time | 35 min | 19 min |
| Tokens written | 152,000 | 86,000 |
| Points within 2 cm of the scan | 90 % | 86 % |
| Typical distance (median) | 0.6 cm | 0.7 cm |
| Faults the user named | none | two: a missing lightning conductor and an implausible ledge |

- **The numbers were close, the faults were not.** By distance alone, `medium` would have looked good enough.
- **`medium` left the conductor out without saying so.** A silent gap is worse than a known one.
- **The comparison is weak.** It is one run each, and the user had seen the `xhigh` tower before and could have recognised it.
- **`xhigh` did not prevent wrong readings.** The parts list was written at `xhigh` too, and most of the eight wrong readings of part 1 were in it. More thinking did not replace a look at the raw points.
- **Effort matters less for time than for tokens.** More than a third of all agent hours went into tests, checks and waiting for them, and those take equally long at any setting.

**What was not tried:** `medium` for simple parts such as plain walls, with `xhigh` for reading the scan and for what the cameras see from close by. The church was modelled at `xhigh` throughout, and only its tools were written at `medium`, so nothing in the logs answers that.

## Three experiments that followed

All were run on 2 January 2027. The first two were suggested here before, and the third came from a question of the user. Their results stand below each of them. None of this is a working rule.

The whole church should not be rebuilt with `medium` and a new way of working at the same time. Nobody could tell which of the two made the difference, and it could cost another 50 hours or more. Small experiments answer more.

### 1. The naming test

An agent gets the raw points and close pictures of the small things and answers only one question about each: what is it? It runs once at `medium` and once at `xhigh`. Nothing is built.

- **What it tests:** whether a look at the raw points, with no other task, avoids the wrong names of part 1. No check found this kind of fault.
- **How it is judged:** against the parts list as the user corrected it. What counts is how many of the wrong readings are avoided, and how many new ones appear.
- **Its limit:** a few answers rest on the user's word and not on the scan, such as the small fitting under the sign. They are left out of the count.

#### Result of the naming test

Two agents named 24 places from the raw points, the surface and sections, one at each setting. They got only the coordinates and a neutral hint, such as "the upright stripe". The answer key was written before the first run.

| | `medium` | `xhigh` |
| --- | --- | --- |
| Right | 16 | 18 |
| Partly right | 5 | 5 |
| Wrong | 3 | 1 |
| Time | 10 min | 18 min |
| Pictures looked at | 41 | 223 |

By where the places came from, as right / partly right / wrong:

| Places | `medium` | `xhigh` |
| --- | --- | --- |
| 7 that the user had corrected | 4 / 2 / 1 | 3 / 4 / 0 |
| 10 that the agents had corrected themselves while building | 8 / 1 / 1 | 8 / 1 / 1 |
| 7 that were named rightly the first time | 4 / 2 / 1 | 7 / 0 / 0 |

- **Both avoided five of the user's seven corrections:** the year, the open white door, the cracks, the stain on the blue band, and the rain pipes. They took the bare stripe for a repair with cement, though, and not for peeled paint.
- **Both repeated the other two.** They called the thin bars in the railings a mesh, though `xhigh` gave their distance of 3 cm rightly. They described the grey strip beside the lightning conductor and did not mention the wire, which is very faint there.
- **`medium` was wrong and sure of it** twice: a ball of the surveyors was a lamp, and a shadow was a crack. `xhigh` had both right. Its one wrong answer, metal strips in place of loose boards, was marked as unsure. But it too was sure of the mesh.

**What follows from it.** A naming step of its own before building is cheap and avoids most wrong names. It does not replace the user's look at the list, and very thin things need a search of their own.

**How far it can be trusted.** It is one run each, so 16 against 18 is a small difference. The answers were scored by the agent that wrote the key, which knew which run was which. For the ten places that the agents had corrected, the key rests on their later work and not on the user's word. The task also said that a thing may be a fault of the scan, and such a hint may have helped. The small fitting under the sign was left out, because only the user's word settles it.

### 2. One tower, built twice more

| Run | Effort | Way of working | What it shows |
| --- | --- | --- | --- |
| Already done | `xhigh` | as it was | the baseline, about 9 agent hours for each tower |
| A | `xhigh` | changed | whether the changes save time at the same quality |
| B | `medium` | changed | whether `medium` is good enough |

The changed way of working, from the findings above:

- Small things are named from the raw points before anything is built (part 1).
- Where the scan ends, nothing is filled in without asking (part 1).
- The tower is checked after several corrections, not after each. The whole check, the double build and all project checks run once, at the end (part 2).
- Large visible choices are asked before planning, small ones are decided and written down (part 3).
- The time is estimated after the first finished part, and again when the task changes (part 4).

What keeps the comparison fair:

- Both runs start from the project as it was just before the towers were built, with the same materials, tools and parts list.
- The agents see neither the finished towers nor this report's list of mistakes.
- Hours and tokens are counted in the same way as for the first rebuild, and waiting is counted apart.
- The user judges the pictures without knowing which run made them. They know the finished towers, so the comparison of A with B is the fairest.
- Missing things are counted against the parts list, because `medium` left one out without saying so.

**What to expect.** This is a guess: A saves mostly time for testing, and B mostly tokens. If B holds up, a mix is the next thing to try: `medium` for plain parts, `xhigh` for reading the scan and for what the cameras see from close by.

**What it cannot show.** It is one run each, so a strong hint and not proof.

#### Result of the two towers

**The changed way of working took about a fifth of the time, and the user liked its tower at `xhigh` best.** They chose among three versions of the left tower, shown without names.

| | First build | Run A, `xhigh` | Run B, `medium` |
| --- | --- | --- | --- |
| The user's choice | | best | |
| Modelling time | about 7 h for each tower | 1.5 h | 1.1 h |
| Tokens written | about 830,000 for each tower | 296,000 | 192,000 |
| Points within 2 cm of the scan | 95 % | 94 % | 94 % |
| Typical distance (median) | 0.08 cm | 0.13 cm | 0.09 cm |

The 7 hours are half of the 13.6 that the first agent spent on modelling both towers. Plans, tools and closing work are not in them, so they are less than the 9.2 hours of part 4. The distances were measured anew, for all three with the same points.

What differs in the small things, judged by the finished parts list:

| Thing | Run A | Run B |
| --- | --- | --- |
| Cord below the left opening, listed as a crack | recognised | built as a crack |
| Wooden heads of the yokes, listed as levers | recognised | taken for irons |
| Weather vane, listed as a clump | left out, because its form is not clear, and said so | built |
| Boards on the beams, listed as wires | thin sheets, one piece missing | thin sheets |
| Two small bells | taken for a round housing | taken for a bent iron |
| Light blue foot of the bell chamber | built white, in doubt | built white, in doubt |

- **Most of the gain comes from the way of working.** `medium` saved about 20 minutes more and got more names wrong. In the naming test it took the same cord for a crack as well.
- **The first build stays the most complete.** It found the most small things and lies slightly closer to the scan above the large cornice. Run A wrote that the back, the nave side and most of the upper part are nearly clean.
- **Both runs estimated well** after the first finished part: about 1 h 45 min for 1 h 30 min, and about 1 h 20 min for 1 h 10 min.

**How it differed from the suggestion.** Only the left tower was built. Both runs started when the tools for the towers were finished and nothing was modelled, because the naming needs the view of the points. They had the first plan for the towers. Nobody looked at their work in between, while the first agent got weak work back.

**How far it can be trusted.**

- It is one run each, and the user judged once, from four views.
- The user had seen two pictures of run A before. In one overview a piece of the right tower showed in the first build, which could have given it away.
- The brief said that some names in the list were wrong. The first agent did not know that.
- The first agent built two towers side by side, so half of its time is a reckoned number.
- Each new run passed its checks with more than 30 written reasons. Most name points from the air that lie about 5 cm off, which both found independently. The reasons were not checked one by one.

### 3. One tower from nothing

The user asked whether tools and materials would not have to be new for every model. In the first rebuild, the tools, the parts list and the rough shapes took 9.7 hours, and the materials and repeated parts 7.6. The tools work for any building. The list is new each time, and the materials are in part.

So the left tower was built once more, at `xhigh` and in the changed way of working, from the scan and the tools alone. The parts list, the materials, the builders for windows and mouldings, the first plan and the finished front were taken away. The user's wishes stood in the brief.

#### Result of the tower from nothing

**It took as long as run A, which had everything ready. The user still chose run A**, among three versions without names.

| | First build | Run A | From nothing |
| --- | --- | --- | --- |
| The user's choice | | best | |
| Parts list and materials | ready | ready | made by itself |
| Time | about 7 h of modelling | 1.5 h | 1.5 h |
| Tokens written | about 830,000 | 296,000 | 291,000 |
| Points within 2 cm of the scan | 95 % | 94 % | 92 % |
| Typical distance (median) | 0.08 cm | 0.13 cm | 0.33 cm |

By its own notes, the list took 16 minutes, the materials about 12, the modelling about 48, and checks and notes 11.

- **The list was good.** It has 34 entries. It named the cord, the yokes and the weather vane rightly, without any list to start from.
- **The paint is its weak side.** It is smoother and more even than in the scan and in run A, and the agent said so itself. The user gave no reason for the choice, so that this decided it is a guess.
- **It missed things too.** Most boards on the beams are missing or in the wrong place, two small bells were not recognised, and the foot of the bell chamber is white and not light blue, as in runs A and B.

**What follows from it.** For one tower, starting from nothing costs little time. Finished materials probably help the look more than the speed, so a new building deserves more time for them.

**How far it can be trusted.**

- It is one run, judged once. The user had chosen run A before and could have recognised it. All but the left tower was hidden in the pictures.
- A whole church needs many more kinds of materials than one tower, so half an hour says nothing about those 17 hours.
- The brief rested on what this report found. It said, for example, to look for very thin things such as wires and cords.
- It passed its checks with 34 places that have a written reason, most of them for a second, blurred layer of points about 5 cm off. The reasons were not checked one by one.
