# Design

## Context

Why this is needed is in [proposal.md](proposal.md). The rules of the look are in `docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md`, and its part "For the final look" lists what was left to this step.

Everything below was tried on 2026-12-29 on the finished church. The pictures are in `out/church/plan-look/` of the worktree, which Git ignores. The colours were tried in a copy of the code, so nothing of it is in the repository yet.

The user approved the front in the afternoon light of 4300 K. The map says that nothing is made up beyond the edge of the scan. The user finds our testing overzealous.

## Goals / Non-Goals

**Goals:** nine pictures in which the church is what one sees, in light that shows it, on a floor that nobody notices.

**Non-Goals:** no change to the shape of the church or its ground. No other sun, warmth or contrast for *main*, *straight-on*, *door*, *right-side* and *belfry*.

## Decisions

### 1. The floor is one plane, as high as it goes below the edge of the ground

The plane is the highest one, in the mean along the edge, that is nowhere above the lower edge of entry 234. For the church it is z = -0.455 - 0.0086 x + 0.0440 y. It lies 3 to 28 cm below that edge in front and along both sides, and up to 94 cm at the back. The gap is closed with an upright strip in the material of the ground's side. Strip and floor exist only in the film pictures.

The floor is lit as if it were level: its shader gets the direction straight up as its normal. The plane leans by 2.6 degrees, which the low sun would show.

| Tried | Pictures | Result |
| --- | --- | --- |
| **The highest plane below the edge, lit as level** | `tight-main`, `sheet-sun`, `new-main` | **Chosen.** Even in every picture, and in *main* the side of the ground is hardly higher than now |
| Level at the lowest edge, the side reaching down | `floor-flat-*` in `sheet-floor` | Even, but at the back the side becomes a wall 4.2 m high, which fills the lower quarter of *back-left* and *back-right* |
| A plane fitted to the edge and lowered below it | `floor-plane-*` | Good at the back, but in *main* the side is about twice as high at the front corner |
| The present floor, lit as if it were level | `floor-up-*` | The waves are gone, but the edge of the ground still swings up and down, and shadows still bend over the slopes |

`pictures.py` takes the material from the object of the first part of that entry. An entry without a material gets a strip without one.

### 2. Four cameras have a sun of their own

A `[[film]]` entry may say `sun = [x, y]`, where the sun stands as seen from the church. Without it the sun stands at 1, -0.42, as approved. Height, strength, warmth and exposure are the same for all, and the computed sky turns with the sun. A `[[camera]]` of the comparison pictures refuses the key.

| Camera | Sun | What it does |
| --- | --- | --- |
| *left-side*, *air* | -1, -0.42 | the mirror image of the approved one. The left wall looks like the right one, and in *air* both visible sides are lit |
| *back-left* | -1, 0.35 | the long side is fully lit, and the back wall is grazed, so that it stays a little darker and the corner reads |
| *back-right* | 1, 0.35 | the same from the other side |

- **More light from the sky lost.** With three times as much (`sky-left-side-3x`, `sky-back-left-3x`, `sky-air-3x` in `sheet-sun`) the marks can be seen, but the walls turn mauve, the white turns blue, the sky burns out, and the evening is gone.
- **A sun further behind the church lost**, at 0.6 and 1.2 (`sun-back-*-rear`, `sun-back-*-rear2`): side and back are equally bright, and the building looks flat.
- **The mirrored sun lost for the back** (`sun-back-left-mirror`): the back wall stays black.
- ***belfry* keeps the approved sun.** Its roof is in shade, but the bell chamber, which it is about, is well lit.

### 3. The cameras at the back get a longer lens and do not move

| Camera | Stands at | Looks at | Lens |
| --- | --- | --- | --- |
| *back-right* | 27, 66, 5 as now | 3, 38, 8.6, was 2, 41, 7 | 32, was 28 |
| *back-left* | -27, 64, 5 as now | -4, 38, 8.6, was -3, 41, 7 | 32, was 28 |

The whole church stays in the picture and fills its width, and only a strip of floor is left. The others stay: in none of them does the floor take much, and *main* is approved.

- 36 mm (`cam-back-*-B` in `sheet-back`) cuts off a tower.
- Four closer places (C, D, E and G) lost. From there the upright side of the ground takes the place of the floor, and from low down it hides the foot of the church.
- **Standing still has another reason:** `surroundings/grass.py` makes the grass finer near these cameras. Had they moved, the ground would have to be built and checked again.

### 4. Four colours

Tried in one build of the whole church. Compare `small-slab` and `small-tiles` with the scan.

| What | Now | New |
| --- | --- | --- |
| Slab 233, `_SLAB_GROWTH` in `nave/behind_towers.py` | growth 0.9 to 1.0, at the front edge 0.4 | (1.0, 0.68, 0.16), (1.75, 0.70, 0.22), (2.1, 0.72, 0.62), (3.43, 0.74, 0.72) |
| The same, `stone.DUST` | none | 0.55 where the growth is 0.1, rising to 1.0 where it is 0.7. It makes the grey brown and the edge beige |
| Ledges behind the cover of the gable (33), `front/gable.py` | bare | growth 0.66, dust 0.8 |
| Ends of the roof tiles, `_SHADE` in `kit/roofs.py` | 0, 0.1 | 0, 0. The ends keep their step of 1 cm, which was measured |
| Back wall of the wing, `shaded()` in `kit/worn_plaster.py` | main 182, 127, 100; second 165, 124, 117; older 187, 145, 116 | main 180, 121, 106; second 163, 117, 124; older 185, 138, 121 |

The scan shows the ledge partly darker than this. It stays like that, because the cover hides it in every film picture but *air*.

### 5. Large pictures are twice as wide and high, with the samples they have now

`film --large` doubles the size of each camera and writes `main-afternoon-large.png`. It works together with the other options.

Measured on this computer, for one picture of 3840 by 2160:

| Picture | Samples for each pixel | Time |
| --- | --- | --- |
| *main*, graphics card | 160, as now | 39 s |
| *main*, graphics card | 512 | 75 s |
| *door*, graphics card | 512 | 210 s |
| *main*, processor alone | 160 | 789 s, 13 minutes |

**More samples lost.** 160 and 512 differ by 0.2 of 255 in the mean, and by at most 3 in 99 of 100 values (`big-compare`). Seen at the size of the present pictures, a large one has four times as many samples, so its grain is finer anyway. By these numbers all nine should take about ten minutes with the graphics card, and about two hours with the processor alone.

### 6. What is proven, and how little is run

- **The shape of the church does not change.** In the trial build the vertices, triangles and parts in `church.npz` were equal to those of the present church, number for number. If that holds again, the distances and the thin surfaces cannot have changed, so **no check runs, neither of the church nor of a region.** If it does not hold, something is wrong and gets repaired.
- **The church in the approved pictures does not change.** In the trial, the mean of each square of 10 pixels above the ground shifted by at most 1 of 255 in *main*, *straight-on* and *door*. The limit is 3.
- One test for each new behaviour, on the small house. No test for colours.
- `build --twice` runs once, and the gates only in the hook before the push.

## Risks / Trade-offs

- **The nine pictures do not show one moment.** The sun stands in four places. → Every picture is lit from its own front, and nobody sees two of them as one. The README says so.
- **At the back the side of the ground looks up to 1.3 m high in the pictures**, though it is 40 cm in the church file. → It reads as the base of an architect's model. The README says that the rest belongs to the floor.
- **Without a graphics card the large pictures are slow.** → They are drawn once, and the usual size stays the default.
- **The new tile ends are in all roofs**, also on the wing. → Looked at in *air* and *back-right*, where nothing was lost.
