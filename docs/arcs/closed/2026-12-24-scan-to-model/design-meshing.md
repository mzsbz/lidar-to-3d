# Design: meshing

The rules of the second stage: from the working cloud to the mesh. Settled with the user on 2026-12-22, after a trial on the sample scan. How the code does it belongs to the change that builds it.

## What a user meets

1. **The mesh has about 1 million triangles.** `--triangles COUNT` sets another target. A surface that has fewer to begin with is not divided further.
2. **Small gaps are closed.** A gap is closed when no part of the surface filling it is further from a point than half the limit. The limit is ten times the detail: 18 cm on the church, 2.5 mm on a chair of 1 m.
3. **Larger openings stay open.** Surface that no point supports is removed, up to close by the points, so that openings have no overhanging rim.
4. **Tiny loose pieces are removed.** A piece is triangles that hang together, and its size is the diagonal of the box around it. Pieces smaller than ten times the detail go, all others stay, however far from the rest.
5. **Both limits follow `--detail`** when it is given, because they are multiples of it. They have no options of their own.
6. **The run says what it did:** how much surface was added to close gaps, how many pieces were removed, and the number of triangles.
7. **The surface faces outward,** taken from the highest points of the scan facing up. A scan made inside a room may come out facing the wrong way round; telling the two apart is left for later.

## Input

The working cloud, with its detail. Ingest records the detail in the cloud next to the shift.

## Trial on the church

Working cloud of 14.2 million points, detail 1.8 cm, Open3D's Poisson reconstruction at depth 11, normals pointed outward on a 10 cm copy. Surface within 3 cm of a point counted as scanned. That number is from the trial, not a rule.

| Gaps closed up to | Added to 4,760 m2 of scanned surface | Seen |
| --- | --- | --- |
| nothing | 0 m2 | the roof is full of small holes |
| 10 cm | 218 m2 | the roof is closed, the spire is not |
| 20 cm | 357 m2 | the spire is closed too |
| 30 cm | 449 m2 | a bulge on the cornice that is not in the scan |

| Pieces removed under | Pieces, of 61,955 | Surface | Seen |
| --- | --- | --- | --- |
| 20 cm | 55,511 | 84 m2 | trees a little thinner |
| 50 cm | 60,580 | 182 m2 | a tree loses most of its crown |

The pieces were counted with gaps closed up to 10 cm. The pictures were taken before simplifying to 1 million triangles. The limit of ten times the detail, 18 cm, was not tried itself.

Accepted: the thin crosses on the towers are broken into pieces already, and a few of the smallest are removed. Ledges beside the towers and on cornices keep openings wider than the limit.

## Memory

Must fit in 15 GB on the sample scan at the default detail. In the trial, the surface took 7.8 GB, and simplifying an earlier one 9.6 GB.

## Left to other sittings

- **Export:** whether a viewer shows both sides of the surface, which matters at openings and for scans made indoors.
- **Later:** scans made indoors, and thin objects such as crosses and wires.

## Entries

- **2026-12-23, built.** Building meshing showed cases that the rules above did not foresee. Where an entry differs from a rule, the entry holds.
  - **Rule 7, which side is outside.** The highest points of the church are spires and crosses, which face nowhere in particular. The surface of the trial was inside out: of what is seen from above, 6 % faced up. The outside is now the side that can be seen from above and from the sides. A facade alone, seen equally well from both, faces one way throughout, and the run says that the outside is not clear.
  - **Rules 2 to 5, the limits. Decided by the user:** point density and size of the scan decide together, without a threshold. The limits are ten times the larger of two numbers, the detail and the distance between the points. On a scan as dense as its detail the two are nearly the same, and the church keeps its 18 cm. A coarser scan is measured by its points, and `--detail` moves its limits only when it is coarser than they are. The run says so when the points clearly decide. There is one measure for the whole scan, so parts more than about twice as sparse as the rest get holes. `--crop` to such a part gives it a measure of its own.
  - **Rule 1, the number of triangles** is about what was asked for, usually up to 1 % below. The least is 100. With far fewer than the default, small pieces may vanish although they are above the limit of rule 4.
  - **Rule 4, pieces** hang together through shared corners. The trial counted them through edges, so the numbers in its table are higher.
  - **Too little memory. Decided by the user:** the run stops before the long steps and names a `--detail` that should fit. It does not build a coarser surface by itself. It counts on 1 GB and another 0.5 GB for every million points.
  - **Two more refusals:** a scan longer than 16,000 times the measure, and a scan without a piece of ten times the measure. Against a stray point far away a finer `--detail` does not help, only `--crop` does.
  - **Measured on the church,** 14.2 million points, 16 threads: 225 s and 8.1 GB for all processes together. 345 m2 were added to 4,770 m2 scanned, about 31,000 pieces removed, and 995,015 triangles are left. 95 % of the surface is within 2.8 cm of a point and all of it within 9.2 cm. 99.4 % of what is seen from straight above faces up. `tests/check_sample_scan.py` measures it again.
- **2026-12-23, undersides.** Part of the underside of the raccoon figurine's base faced inward, because meshing never looked at a surface from below.
  - **Rule 7, which side is outside.** The surface is now also looked at from below. Such a look counts 0.003 of one from above, so it decides only where nothing better is known. The votes are passed on between neighbours for 100 rounds instead of 30, so that they reach the middle of a wide underside.
  - **Covered ground. Accepted by the user:** ground hidden from above, under trees or a wide low roof, may turn over in part. Under a generated roof 300 measures wide and 20 high, 84 % of the covered ground still faces up; under one of 200, all of it. In a trial on the thinned points, 1.15 % of the lowest surface facing up turned on the church and 0.54 % on the street.
  - **Thin edges. Accepted by the user:** a strip along the thin edge of a stone tool, about 6 measures thick there, faced inward before and is now slightly wider. The 100 rounds cause it. The 11 stone tools were meshed in one process with the old and the new settings, not with the finished command: 7 lose more than 0.1 points of what shows its front, none gets better, and 3 stay at 100 %. The worst are stone 2, with 0.32 points from above and 0.41 from below, and stone 8, with 0.36 and 0.37.
  - **Small flat boxes** whose sides run along the axes of the scan get better, but keep a wrong part: in 24 trial runs with other random points, 87.1 to 97.3 % of the underside of a generated box of 120 x 120 x 15 measures was right.
  - **What lost,** all in trials on thinned points: a weight of 0.05 from below turned 3.6 % of the church and 4.9 % of the street. Spreading from well-seen parts into weakly seen ones depended on a threshold, and no single one worked. Ignoring grazing looks did nothing for boxes. 300 rounds took 66 s on the church instead of about 26 s.
  - **Measured on finished meshes,** before and after. "Above" and "below" are 48 directions each, with 4,000 rays per direction for the raccoon and 20,000 for the stone.

    | Mesh | Measured | Before | After |
    | --- | --- | --- | --- |
    | Raccoon | nearly level surface in the lowest 6 mm that faces up | 10.0 cm2 | 0.0 cm2 |
    | Raccoon | shows its front from below | 93.96 % | 100.00 % |
    | Stone tool 1 | shows its front from above | 98.27 % | 98.09 % |
    | Stone tool 1 | shows its front from below | 97.42 % | 97.20 % |
    | Street | faces up, seen from straight above | 96.36 % | 96.20 % |
    | Church | faces up, seen from straight above | 99.4 % | 99.35 % |
    | Church | time and memory of meshing | 225 s, 8.1 GB | 222 s, 7.8 GB |

    The church's numbers from before are those of the entry above; the others were measured again on the same day.
- **2026-12-24, thin edges and small flat boxes.** A strip along the thin edge of a stone tool faced inward, and so did part of the underside of small flat boxes.
  - **Two causes.** On a thin edge, points of the top and the bottom are neighbours with parallel normals, so they pushed each other to the same side. On the thinned points of stone tool 1, cutting only the links between points of different sides brought the wrong points from 232 to 1. On small boxes a few points get a wrong vote, and the sides of the box, which are right, could not correct them: across a right angle the influence was zero.
  - **Rule 7, which side is outside.** Neighbours are now compared by where they lie as well. The neighbour's normal is mirrored along the line between the two points. On an evenly bent surface, and across the edge of a box, this gives the normal that belongs there. Where the mirrored and the plain normal disagree about the side, the influence is 0: these faces lie back to back or stacked, and one says nothing about the other. The weight from below and the 100 rounds stay.
  - **Hidden ground. Accepted by the user:** more of it turns over, mostly under plants close above it. In a trial on the thinned points, 4.86 % of the lowest surface facing up faces down on the church (1.15 % before), 10.3 % on its cropped tower (4.3 %) and 1.7 % on the street (0.5 %). That it is grass and plants on the church is likely from its place and was not checked.
  - **The street. Accepted by the user:** it loses about 0.3 points of what is seen from straight above. The table has the measured number.
  - **Not solved, knife-sharp edges (#29).** A generated lens 120 measures wide whose top and bottom meet at 44 degrees shows its front in 37.5 to 52.0 % of what is seen of the finished mesh from below, 1.6 to 1.7 % before. With an upright edge 2 high it is 100 %. Whether what is left on stone tools 2, 8 and 10 has this cause was not checked.
  - **Not solved, level plates thinner than 8 measures along the axes of the scan (#29).** Generated plates of 100 x 100 and 4, 5 and 6 thick show their front in 80.1 to 100 % of what is seen of the finished mesh from below, 5.9 to 18.3 % before. Turned about the vertical axis, all are at 100 %. The numbers of these two points come from trials with 12 different random clouds for each shape.
  - **What lost,** all in trials:
    - Mirrored everywhere, without the 0: slightly better on stones, but it turned 14 % of the thinned points of the church and 11 % of those of the street.
    - Weakening neighbours that lie across the surface: good on stones, but 4 to 7 % of the underside of small level boxes was wrong.
    - Fading the influence instead of the 0: the same on stones, 1 to 1.5 points better on plates, but more hidden ground turned on the church, 5.1 and 5.5 % in two strengths.
    - 30 rounds instead of 100: ground under generated roofs 200 and 300 measures wide failed its tests.
  - **Measured on finished meshes** from the command, before and after, except where the table says otherwise. The share that shows its front, seen from straight above with 400,000 rays, and from 48 directions above and 48 below with 20,000 rays each.

    | Mesh | Straight above | 48 above | 48 below |
    | --- | --- | --- | --- |
    | Stone tool 1 | 100.00, now 100.00 % | 98.09, now 100.00 % | 97.19, now 100.00 % |
    | Stone tool 2 | 99.97, now 99.96 % | 95.54, now 99.18 % | 94.09, now 99.05 % |
    | Stone tool 8 | 99.69, now 99.80 % | 97.21, now 99.17 % | 97.16, now 99.21 % |
    | Stone tool 10 | 100.00, now 100.00 % | 98.20, now 99.41 % | 93.34, now 96.97 % |
    | Raccoon | 100.00, now 100.00 % | 100.00, now 100.00 % | 100.00, now 100.00 % |
    | Street | 96.15, now 95.90 % | 74.71, now 74.36 % | 29.72, now 29.86 % |
    | Church, only the meshing stage | 99.28, now 99.31 % | 96.80, now 96.77 % | 19.23, now 19.54 % |

    The street and the church were not scanned from below, so what is seen there from below is mostly the back of the ground, which is right.
  - **Time and memory on the church.** `tests/check_sample_scan.py` measured 267 s and 8.0 GB for meshing, 222 s and 7.8 GB the day before, and 99.30 % seen from straight above facing up, 99.35 % the day before. The meshing stage alone, run one after the other on the same day, took 250 s with the change and 223 s without. Deciding the side on its 2.07 million thinned points took 44 s with the change and 26 s without.
- **2026-12-24, one thread for small scans.** Building the surface crashed now and then on small scans, for no reason that lies in the scan (#12). The user had to start the command again.
  - **The crash.** Open3D's Poisson reconstruction ends its process with a segmentation fault. It was first seen in a script that meshed about 40 small generated scenes per run, in one of its first four runs, on a scene of small balls. Afterwards five such scenes, 450 to 58,089 points, were built again and again, only the reconstruction: one crash in about 580 builds with all threads, none in about 1,900 with 1 or 4 threads. All with Open3D 0.20 and 16 processor threads. A race between its threads fits this and is not proven. Nobody has seen a crash above 3 million points.
  - **One thread up to 3 million points, all threads above. Decided by the user.** What counts are the points after thinning. The limit is where the two take about the same time, not where crashes stop.
  - **Time of the reconstruction alone,** 16 threads, in trials on the working clouds. One time means a single run.

    | Working cloud | Points | One thread | All threads |
    | --- | --- | --- | --- |
    | Stone tool 1 | 150,000 | 0.88 s | 8.55 s |
    | Raccoon | 526,000 | 2.23 s | 11.62 s |
    | Church, cropped tower | 1.07 million | 9.95 s | 28.52 s |
    | Church, square cut | 1.5 million | 15.7 and 14.9 s | 24.1 and 23.4 s |
    | Street | 2.77 million | 16.3 and 17.6 s | 13.3 and 12.7 s |
    | Church, square cut | 3 million | 25.5 and 25.4 s | 28.1 and 28.2 s |
    | Church, square cut | 5 million | 42.2 and 45.0 s | 36.2 and 36.2 s |
    | Church, square cut | 8 million | 75.4 and 69.9 s | 52.1 and 51.1 s |
    | Church, whole | 14.2 million | 155.2 s, 7.7 GB | 84.7 s, 8.0 GB |

    The memory is the peak of the process.
  - **What lost:**
    - One thread always: 70 s more on the whole church.
    - One automatic retry: it hides the crash and doubles the wait, for a case never seen on large scans.
    - 4 or 8 threads on large scans: 81.6 and 78.6 s on the whole church against 84.7 s, no gain worth a rule.
  - **Accepted by the user:** a scan just below the limit can take longer, the street by about 4 s.
  - **Checked for crashes:** the finished code built the same five scenes 3,300 times, in three processes at a time, without a crash.
  - **Measured with the finished command,** before and after, one run each on the same day. Meshing is the time from its first line to that of the next stage.

    | Scan | Whole command | Meshing | Triangles |
    | --- | --- | --- | --- |
    | Stone tool 1 | 9.8, now 2.0 s | 9.5, now 1.7 s | 79,888, now 79,888 |
    | Raccoon | 38.2, now 28.4 s | 13.6, now 4.0 s | 306,436, now 306,436 |

    Both show their front in 100.00 % of what is seen, before and after, from straight above with 400,000 rays and from 48 directions above and 48 below with 20,000 rays each.
  - **The church,** 14.2 million points, is above the limit and still uses all threads. `tests/check_sample_scan.py` measured 265 s and 7.5 GB for meshing, 994,269 triangles, and 99.30 % seen from straight above facing up. The run before this change had 267 s, 8.0 GB, 994,260 and 99.30 %.
