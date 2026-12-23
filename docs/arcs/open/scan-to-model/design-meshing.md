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
