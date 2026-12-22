# Design

## Context

Region: meshing, plus the boundary changes of amendment 2 in `docs/arcs/open/scan-to-model/map.md`. The rules are in `design-meshing.md` beside it and are not repeated here. This document says how the code keeps them.

Measured on 2026-12-22 and 23 with a throwaway version of the design below. The church is the sample scan's working cloud, 14.2 million points at 18.2 mm. 16 processors, 15 GB of memory, Open3D 0.20.

| Step on the church | Time | Peak memory |
| --- | --- | --- |
| Read, spacing | 7 s | 1.4 GB |
| Normals | 9 s | 2.8 GB |
| Which side is outside | 17 s | 4.8 GB |
| Poisson, depth 11, 14.1 million triangles | 77 s | 7.3 to 7.8 GB |
| Distances, gaps, pieces | 24 s | 5.6 GB |
| Simplify 9.0 million triangles to 1 million | 64 s | 7.1 GB |

| Result on the church | |
| --- | --- |
| Surface added to close gaps | 346 m2 to 4,761 m2 scanned |
| Pieces removed | 29,110 of 35,974, 42 m2 |
| Triangles | 994,728 |
| Surface to the nearest point, in details | 1.55 at the 95th percentile, 5.1 at most |
| Points to the surface, in details | 0.18 at the median, 2.0 at the 90th percentile. The rest are sparse twigs without a surface |
| Moved by simplifying, in details | 0.05 at the median, 0.36 at the 99th percentile |
| Front seen from straight above, from all sides | 99.4 %, 95 % |

The trial scripts of the sitting were not taken over. Three things in them do not hold:

1. Their surface was **inside out**: only 5.7 % of what is seen from above faced up. The highest 1 % of the points are spires and crosses, whose normals average -0.06 in Z, which is noise.
2. Their gaps and pieces were found through shared edges, their gap distances at corners only. See decisions 5 and 6.
3. Their simplifying let small pieces vanish, up to 1.8 m from what was left. See decision 7.

## Goals / Non-Goals

**Goals:**

- One path through the code for every scan, large or small, dense or coarse.
- Every number in the code is a multiple of the detail or a pure number.

**Non-Goals:**

- Telling a scan made inside a room from one made outside, thin wires and crosses, and viewers that show only the front. `design-meshing.md` leaves them to later sittings.
- The same bytes on every run.

## Decisions

### 1. Modules and boundaries

| Module | Holds |
| --- | --- |
| `meshing.py` | `Mesh`, `check_triangles`, `run`, and the steps: spacing, checks, surface, gaps, pieces, simplifying, messages |
| `facing.py` (new) | Which side of each point is outside. Arrays in, arrays out |
| `workers.py` | Gains `alone`, which runs one function in a process of its own |
| `messages.py` (new) | `three_digits` and `points`, moved out of `ingest.py`, because a stage never imports another stage's functions |

`facing.py` belongs to meshing. `workers.py` and `messages.py` now serve two stages, so they belong to the spine like `interrupts.py`. No shape changes owner.

| Function | Signature |
| --- | --- |
| `WorkingCloud.write` | `(work, points, shift, detail)`, and the property `detail` |
| `meshing.run` | `(cloud, triangles, work) -> Mesh` |
| `pipeline.run` | `(scan, output, crop=None, detail=None, triangles=1_000_000, move_to_origin=False, keep_work=False)` |

The detail is a comment in the header next to the shift, `comment detail 0.018232475`, written with `repr`, so it comes back exactly. `write` refuses a detail that is not finite and above zero with `ValueError`, and `detail` raises a `LidarTo3dError` when the line is missing or unusable. The colour cloud does not get it: nothing would read it there.

No module imports Open3D when it is loaded, as before.

### 2. One process that can be ended

Open3D holds Python's lock during its long calls. Measured: during normals, Poisson and simplifying, no other thread of the process ran at all, and a Ctrl-C took effect only when the call returned. On the church that is up to 80 s. A thread cannot help, so the whole stage runs in one child process.

`workers.alone(function, *args)` starts it, waits for its result and returns it. What it does, each point tried:

1. **Start:** method `spawn`, with SIGINT blocked in the main thread while the child starts, so the child inherits the block and a terminal's Ctrl-C reaches only the command. `interrupts.held()` covers the start, so no press can fall between the child's start and the `finally` that ends it.
2. **Ctrl-C:** the command waits on a pipe, where `KeyboardInterrupt` is raised at once. A `finally` kills the child with SIGKILL and waits until it is gone. In the middle of Poisson on 6 million points the command ended after 0.5 s and nothing was left after 0.6 s.
3. **The command is killed:** the child asks the kernel to be killed with its parent, `prctl(PR_SET_PDEATHSIG, SIGKILL)`, and then checks that its parent is still the one that started it. Gone after 0.3 s. The thread that `_end_with_the_command` uses today would wait for Open3D to return, so it is replaced by the same call for the pool's processes as well.
4. **Memory runs out:** the child sets its `oom_score_adj` to 1000, so the system ends it and not the command or another program. The end of the pipe without a result, exit code -9, becomes the `LidarTo3dError` that the pool already uses. A `MemoryError` in the child gives the same message.
5. **A crash in a library:** Poisson ends the process with an abort in some cases. Any other exit code becomes a `LidarTo3dError` with the signal and the last 20 lines the libraries printed.
6. **Output:** the child sends its file descriptors 1 and 2 to a temporary file and points `sys.stdout` at a copy of the original one. So `print` works as everywhere, and what Open3D writes directly, such as "bad average roots: 3", stays out of sight.
7. **Errors:** a `LidarTo3dError` raised in the child is raised in the command as it is. Any other exception is a bug and arrives with its traceback.

The child writes `mesh.ply` itself, so nothing large goes through the pipe. The command never loads the cloud.

One child for the whole stage is enough. Memory does not add up: simplifying peaks at 7.1 GB in the process that ran Poisson before.

**Alternative:** `Pool` with one task runs it in the command's own process, and with two it waits for the task in progress on Ctrl-C. Both are right for ingest's short pieces and wrong here.

### 3. The detail in use

Points are thinned to one per cube, so on a dense scan neighbours are about one detail apart. On a coarse scan they are further apart, and every limit would cut the surface into dots.

**Spacing** is 0.7236 times the median distance to the sixth-nearest other point, over 100,000 points chosen with a fixed seed (all when there are fewer). The factor makes it 1 for one point per square, whether they lie on a grid or at random. Measured in details: church 1.00, flat and tilted dense planes 1.01 and 0.88, one random point per cube 1.28, three times too sparse 3.03. With fewer than seven points it uses the last neighbour there is.

When the spacing is above 1.5 details, it replaces the detail from here on, and the run says so. The step at 1.5 keeps the rule exact, 18.2 mm on the church, for every scan that is about as dense as its detail. A crop of a tower, 11 m high, shows the coarse case on real data: the detail is 2.8 mm, the points are 7.1 mm apart, and the spire and walls come out as surfaces wherever they were scanned.

**Alternative:** leave the limits at ten times the recorded detail. Then a coarse scan either falls apart or closes no gap at all.

### 4. The surface

Lengths in details `d`. All of them are checked by meshing one shape at 0.001, 1 and 1000 times its size: areas agree within 0.05 %.

| Length | Trial | Now | Why |
| --- | --- | --- | --- |
| Normals of the points | 6 cm, at most 30 points | the 30 nearest | On a dense surface the same 30 points. On sparse parts a radius finds none, and Open3D then sets the normal to (0, 0, 1) without a word |
| Sides are decided on a copy with cubes of | 10 cm | 4 d | decision 8 |
| Cells of Poisson | 3.6 cm | 2.2 d | the same on the church |
| Scanned surface reaches | 3 cm | 1.65 d | the same on the church. Just above the 1.4 d of a cube's diagonal |

**Cells instead of depth.** Poisson's grid has `2^depth` cells along `scale` times the longest side, and `scale` must be at least 1.1. A depth alone makes the cells jump by a factor of two with the size of the scan. So the depth is the smallest with `2^depth * 2.2 d >= 1.1 * longest side`, and `scale` is set so that a cell is 2.2 d exactly. The octree is adaptive, so the empty margin costs nothing. `linear_fit=True` as in the trial.

**Depth 13 at most.** Poisson computes in single precision. On a small ball with a stray point further and further away, depth 13 is still within half a detail, depth 14 is visibly rough and depth 15 aborts the process. So a longest side above 16,000 details is refused, with the finest detail that works, rounded up to three digits.

### 5. Openings and gaps

1. Distance to the nearest point, for every vertex.
2. A triangle with all corners within 1.65 d is scanned.
3. The others are divided into patches connected **through shared edges**. For these triangles the distance is also taken at the centre and at the middle of each edge.
4. A patch goes back when none of its distances is above 5 d.

The extra distances matter, because in a gap Poisson's triangles are large. With corners only, holes of 13 d were still closed in up to half of the trials. With them, in 16 trials on flat and tilted, dense and random surfaces, every round hole up to 10 d was closed and every one from 11 d stayed open. They cost 8 s on the church.

### 6. Pieces

Connected **through shared corners**, unlike patches. Two triangles that touch in a corner hang together, while two gaps that touch in a corner are still two gaps. With shared edges for both, the church has 62,000 pieces instead of 36,000, many of them one jagged surface counted as several.

The size of a piece is the diagonal of the box around its triangles, measured before simplifying. Pieces below 10 d go.

Both kinds of group come from one helper: numbers joined by pairs, each taking the smallest number it reaches, in NumPy. Open3D only connects through edges.

### 7. Simplifying

`simplify_quadric_decimation` with `boundary_weight=100`.

| Weight on the church | 0.1 | 1 (default) | 10 | 100 |
| --- | --- | --- | --- | --- |
| Surface lost by more than 5 d | 0.19 % | 0.003 % | 0.0003 % | none in 1 million samples |
| Largest distance of lost surface | 152 d | 97 d | 86 d | 4.7 d |
| Length of the rims, 15,775 m before | 10,372 | 13,127 | 14,878 | 15,448 |

It is not slower and moves the surface no further. In small scenes rims moved by at most 1.4 d.

**The number is about, not exact.** Open3D stops at the target or one below, or earlier when nothing more can be collapsed. Simplifying also breaks thin bridges, so pieces below 10 d appear again: 1,383 on the church. They are removed after it, which is why the church ends at 994,728. They count as removed pieces in the message.

**Bounds for `--triangles`.** At least 100. A ball simplified to 1 triangle is empty, to 100 it is still a ball. No upper bound, since a surface with fewer stays as it is. Far below the default a scan with many pieces loses some: at 100,000 the church keeps 98,177 triangles, at 10,000 it keeps 263 of 6,857 pieces, and at 1,000 it cannot go below 3,610. When the result is more than a tenth above the target, the run says that it cannot be simplified further. When nothing is left, it is an error that suggests a larger number.

**Alternatives.** VTK's version, which Open3D also offers, has no weight for rims. Merging points in cubes is faster but gives even triangles on flat walls, where none are needed. A new dependency has no reason: this step is neither the longest nor the largest.

### 8. Which side is outside

Poisson needs normals that agree. Open3D's `orient_normals_consistent_tangent_plane` passes one direction from point to point. It is not reliable enough: one wrong step turns everything behind it.

| Share of what is seen from outside that shows its front | Church 18 mm | 26 mm | 36 mm | 55 mm |
| --- | --- | --- | --- | --- |
| Open3D, then turned as a whole | 89 % | 63 % | 59 % | 57 % |
| Below | 98 % | 98 % | 98 % | 97 % |

These numbers compare the normals of the points before the surface is built. Open3D's way also fails on flat scans, because it needs points that are not in one plane.

`facing.py` decides instead by what can be seen from outside:

1. **Copy:** in each cube of 4 d, the point nearest to its centre, with its own normal. Normals estimated again on the copy would mix a small piece with whatever is near it.
2. **Votes:** for each of 48 directions spread evenly over the upper half sphere, the outermost point in every square of 6 d is seen. It gets `normal . direction` as a vote, and its absolute value as weight.
3. **Tie-break:** a fifth of the vote goes to a fixed side, the main horizontal direction of the normals. It only decides where front and back are seen equally, as on a facade alone. Without it such a surface came out in patches.
4. **Smoothing:** 30 rounds in which each point adds the average vote of its 8 nearest neighbours, times `c * |c|` with `c` the product of the two normals. So the sign of a normal as estimated does not matter, and neighbours across a sharp edge count little.
5. **Hidden points,** which no vote reached, are looked at again without the others, until none is left.
6. **Passing on:** each point turns its normal to agree with the nearest point of the copy.

When the smoothed vote is below a fifth of its weight on half of the copy or more, the outside is not clear and the run says so. Church 4 %, cropped tower 6 %, facade alone 100 %.

On a model town with known normals, the ground, the outer walls, the roofs and the ball are all right. On the cropped tower, whose missing walls let both sides be seen, 85 % agree with the whole church, as with Open3D's way.

**What it cannot do:** two surfaces that face apart and are less than about 8 d from each other, 15 cm on the church, can get the same side. A free-standing wall was right on both sides from 8 to 30 d. A hidden room gets one side throughout, but maybe the wrong one, as rule 7 allows.

### 9. Refusals before the expensive steps

In this order, in the child, after reading the cloud and finding the detail in use:

1. **Too small:** the diagonal of the points' box is below 4 d. The surface reaches at most 1.65 d beyond the points, so no piece could get to 10 d. It also keeps single points away from Open3D. Same message as when no piece is left at the end.
2. **Too long:** decision 4.
3. **Too much memory:** 1 GB plus 0.5 GB per million points, against `MemAvailable` in `/proc/meminfo`.

| Points | Estimate | Measured |
| --- | --- | --- |
| 1.1 million | 1.5 GB | 1.4 GB |
| 6.1 million | 4.1 GB | 2.8 GB |
| 8.5 million | 5.2 GB | 4.7 GB |
| 14.2 million | 8.1 GB | 7.3 to 7.8 GB |

The detail it suggests is the one in use times the points there are, divided by the points that fit, rounded up to three digits. The number of points falls faster than that when the detail grows (to 60 % at 1.4 times and 43 % at twice the detail), so the suggestion fits.

**Refuse instead of building a coarser surface.** Going coarser by itself would need thinning, which ingest owns, or limits that no longer follow the detail, and the same command would give another mesh whenever another program runs. The refusal comes within a minute of the end of ingest and names the option.

### 10. The same scan twice

Poisson runs in threads and adds numbers in changing order. On the church, two runs differed by 4 in 15 million triangles before cutting, and after the whole stage 99 % of the surface was within 0.03 d and 99.9 % within 0.14 d. The same pieces were left. One thread would make it exact and Poisson many times slower, so it stays like this. Everything else is in a fixed order and with fixed seeds.

### 11. What is printed

```
Running meshing
Finding out which side is outside
Building the surface, which can take minutes
Closing gaps and removing loose pieces
Gaps up to 0.182 m are closed: 346 m2 added to 4760 m2 scanned.
Loose pieces smaller than 0.182 m are removed: 30,493.
Simplifying the surface
The mesh has 994,728 triangles.
```

One line as each step starts, since Open3D reports no progress. Lengths and areas have three significant digits. "Simplifying" appears only when it happens, so the count of removed pieces is printed after it. Further lines, only when they apply: the spacing that takes the detail's place, the outside that is not clear, and a target that cannot be reached.

### 12. Proof

| Check | Where | Independent because |
| --- | --- | --- |
| Holes of 9 and 12 d, an opening of 20 d, pieces of 6 and 14 d, on level and tilted, even and random points. Seen by rays through known places | CI | sizes and places are in the test, rays are not used by the code |
| Model town: ground, houses with roofs, a ball, a wall 12 d thick, a floating slab. The front seen from known places | CI | normals follow from the construction |
| Scale: 0.001, 1 and 1000 | CI | |
| Nearest-point distances recomputed in the test by comparing all pairs | CI | plain NumPy on a small scene |
| Processes: Ctrl-C, killed command, killed child, abort, output | CI | real processes and signals |
| The church: time, memory, number of triangles, distances both ways, what faces up | by hand | rays and distances from the finished file |
| The church rendered in Blender with the back of the surface in red | by hand | another program, a person looks |

`tests/check_sample_scan.py` follows the command's output to tell the stages apart. Limits, which catch a regression and promise nothing: ingest as now, meshing 400 s and 10 GB, 950,000 to 1,000,000 triangles, 95 % of the surface within 2 d of a point and all of it within 6 d, half of the points within 0.5 d of the surface and 90 % within 3 d, 300 to 400 m2 added, and 97 % of what is seen from straight above facing up.

### 13. Entries for the rules

Meshing's rules did not foresee these cases. A task adds them to `design-meshing.md` as one dated entry:

- **Rule 7.** "The highest points of the scan" are spires and crosses, which face nowhere. The side is taken from what can be seen from above and from the sides. A facade alone faces one way throughout, and the run says that the outside is not clear.
- **Rules 1 to 5 on a coarse scan.** When the points are more than 1.5 details apart, their spacing replaces the detail.
- **Rule 1.** The number of triangles is about, usually up to 1 % below. At least 100. With far fewer than the default, small pieces may vanish although they are above the limit of rule 4.
- **Rule 4.** Pieces hang together through shared corners. The table of the trial counted through edges, so its numbers are higher.
- **New refusals:** too little memory, a scan longer than 16,000 details, and a scan without a piece of ten details. For the second, `--detail` alone is no answer to a stray point far away, only `--crop` is.
- **Measured** time, memory and areas, and that the trial's surface was inside out.

## Risks / Trade-offs

- [Memory grows between the check and Poisson, or a scan needs more than the estimate] → The child is ended first and the run explains it.
- [The estimate was measured up to 14 million points] → It is linear and above every measurement. A wrong one ends in the message of the line above.
- [An update of Open3D changes Poisson or lets Python run during it] → The version is locked, and the tests on shapes fail when results move. A child process stays right in either case.
- [`prctl` and `oom_score_adj` exist only on Linux] → `pyproject.toml` allows only Linux.
- [Walls thinner than about 8 d, scanned from both sides, may face one way] → Accepted, see decision 8. `--crop` or a finer `--detail` moves the limit.
- [The tests build real surfaces and take seconds each] → Scenes of 10,000 to 60,000 points, 0.3 to 4 s. The CI tests stay below 90 s in total, 35 s of which are there today.
