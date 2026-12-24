Tracking issue for change `surface-threads`, part of the `scan-to-model` arc.

## Summary

Open3D's surface reconstruction sometimes crashes on small scans, for no reason that lies in the scan. The user sees a message that asks to try again, and a second run works. Nothing is lost but time. After this change, the surface of scans up to 3 million points is built with one thread. No crash was ever seen with one thread, and on small scans it is several times faster too.

## Problem

`create_from_point_cloud_poisson`, called in `_poisson` in `src/lidar_to_3d/meshing.py` with `n_threads=-1`, ends the process with a segmentation fault now and then. The same scenes pass when repeated. A race between its threads fits this and is not proven. `workers.alone` keeps the command alive and reports it. The tests on shapes used one thread for this reason.

No run on a scan above 3 million points has crashed so far.

Evidence from when the issue was opened, with Open3D 0.20 and 16 threads:

- A script that meshed about 40 small scenes per run was repeated with Python's fault handler. One run in the first four ended with exit code 139 in `_poisson`, on a scene of small balls. One earlier run ended silently halfway, without the handler, so its cause is not proven.
- Afterwards about 410 runs of the reconstruction alone on five scenes with 16 threads did not crash, nor did about 1,300 with 1 or 4 threads.
- One thread took 0.15 s instead of 1.2 s on the floor scene of the tests.

Evidence from 2026-12-24, same version and machine, through the project's own `_poisson`. The computer ran slower than usual that day.

- Five small generated scenes in turn. With all threads, 6 processes of 30 s: about 170 builds, one crash with exit code 139, inside the call according to Python's fault handler. With one thread, 3 processes of 40 s: 636 builds, no crash.
- Time of the reconstruction alone. One time means a single run.

| Points after thinning | One thread | All threads |
| --- | --- | --- |
| Stone tool 1, 150,000 | 0.88 s | 8.55 s |
| Raccoon, 526,000 | 2.23 s | 11.62 s |
| Church, cropped tower, 1.07 million | 9.95 s | 28.52 s |
| Church, square cut, 1.5 million | 15.7 and 14.9 s | 24.1 and 23.4 s |
| Street, 2.77 million | 16.3 and 17.6 s | 13.3 and 12.7 s |
| Church, square cut, 3 million | 25.5 and 25.4 s | 28.1 and 28.2 s |
| Church, square cut, 5 million | 42.2 and 45.0 s | 36.2 and 36.2 s |
| Church, square cut, 8 million | 75.4 and 69.9 s | 52.1 and 51.1 s |
| Church, whole, 14.2 million | 155.2 s | 84.7 s |

## Proposal

- One thread up to 3 million points, where the two take about the same time, and all threads above.
- A test that Open3D is given the right number of threads on both sides of the limit. The crash is too rare to be a test, so a run of at least 3,000 builds of small scenes checks it once.
- The test that two runs agree gives the second run the points in another order, instead of relying on threads that could crash it.

Decided against:

- **One thread always:** 70 s more on the church.
- **One automatic retry:** it hides the crash and doubles the wait, for a case never seen on large scans.
- **Fewer threads on large scans:** 4 and 8 threads took 81.6 and 78.6 s on the church, no gain worth a rule.

## Consequences

- Small scans finish faster, stone tool 1 by about 8 s and the raccoon by about 9 s.
- A scan just below the limit can take longer, the street by about 4 s.
- Larger scans are built as before. Should one crash, the message still asks to try again.
- The cause inside Open3D stays unknown. A report to its authors needs a smaller reproduction first.
