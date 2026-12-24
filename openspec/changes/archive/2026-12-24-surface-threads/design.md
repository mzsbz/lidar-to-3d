# Design

## Context

`_poisson` calls Open3D's `create_from_point_cloud_poisson` with `n_threads=-1`, as many threads as there are processors. Now and then the call ends its process with a segmentation fault. `workers.alone` keeps the command alive and reports it.

**About the numbers.** They were measured on 2026-12-24 with Open3D 0.20 on a machine with 16 threads, through the project's own `_poisson` in trial scripts, not with the finished command, unless the text says so. The computer ran slower than usual that day.

**The crash,** on five small generated scenes in turn (three sets of small balls, one larger ball and a floor):

| Threads | Processes | Builds | Crashes |
| --- | --- | --- | --- |
| all | 6 of 30 s | about 170 | 1, exit code 139, inside the call according to Python's fault handler |
| one | 3 of 40 s | 636 | 0 |

Issue #12 adds, from an earlier day, about 410 builds with all threads and about 1,300 with 1 or 4 threads, all without a crash. A race between the threads fits all this. It is not proven.

**Time of `_poisson`:**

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

One time means a single run. The memory is the peak of the process.

## Goals / Non-Goals

**Goals:** no crash on small scans, and no scan that takes much longer than today.

**Non-Goals:** the cause inside Open3D, and a report to its authors, which needs a smaller reproduction.

## Decisions

### 1. One thread up to 3 million points, all threads above

The limit is a named constant, `_ONE_THREAD_UP_TO = 3_000_000`, in place of `_THREADS`. `_poisson` compares it with the number of points it is given: up to and including the limit it passes `n_threads=1`, above it `-1`. The comment at the constant says both reasons, the crash (#12) and the time.

Near 3 million points the two take about the same time. That is why the limit is there, and not where crashes stop: nobody has seen one on a larger scan.

**What lost:**

- **One thread always:** 70 s more on the church.
- **An automatic retry:** it hides the crash and doubles the wait, for a case never seen on large scans.
- **4 or 8 threads on large scans:** 81.6 and 78.6 s on the church against 84.7 s, no gain worth a rule.

### 2. The test of the threads never builds a surface

It replaces Open3D's function by one that notes `n_threads` and returns a single triangle, lowers the limit to a few points, and calls `_poisson` with as many points as the limit and with one more. A trial showed that Open3D's function can be replaced this way with `monkeypatch.setattr`.

The crash itself cannot be a test: one build in about 170 crashed, so a test would nearly always pass without the fix. The tasks repeat the stress run once instead.

### 3. Two runs agree: another order of points instead of threads

`test_two_runs_agree` builds the same small floor twice "with all threads, as for the user: they add numbers up in a changing order". Three ways to go on:

- **Leave it.** Both runs would use one thread. In a trial three such builds were the same to the last bit, so the test would compare a mesh with itself.
- **Lower the limit, so that all threads work.** This keeps the crash in the tests.
- **Give the second run the same points in another order.** Then the numbers are added up in another order too, without threads. Chosen.

Tried on the floor of that test, 6,882 points. How far 99 % of the surface lies from that of the first build with one thread, in measures. The test allows 0.1.

| Second build | Distance |
| --- | --- |
| all threads, 3 builds | 0.00001 to 0.00004 |
| 4 threads, 2 builds | 0.00008 and 0.00009 |
| one thread, points shuffled, 4 orders | 0.00015 to 0.00030 |

So another order disturbs the result more than threads do, and the test gets stricter. It also checks that the two meshes are not identical, so that it cannot turn into a comparison of a mesh with itself unnoticed.

### 4. What else in the tests knows about threads

- **The fixture `here`** sets `_THREADS` to 1. That is no longer needed, because every scene in the tests is far below the limit. It keeps replacing `workers.alone`.
- **Tests without `here`** used all threads and could crash. Now they use one, like the user's small scans.
- **Two comments,** in `test_warnings_of_open3d_do_not_appear` and `test_too_few_triangles_for_any_piece`, explain themselves with the timing of threads. They get corrected. What the tests do stays.

### 5. Nothing relies on the exact number of triangles

On the whole church, one thread gave 14,271,506 triangles and all threads 14,271,510. The tests on shapes already ran with one thread. The other tests that build a surface, and `tests/check_sample_scan.py`, compare with ranges, and `pipeline-meshing` says that two meshes need not be the same.

## Risks / Trade-offs

- **[One thread may crash as well, only more rarely.]** → A second stress run through the new code. 600 builds would say little: one crash was seen in about 580 builds with all threads, counting the 410 of the issue, and at that rate 600 builds pass without any in about one of three cases. 3,000 builds pass in fewer than 1 of 100, and take a few minutes. If one crashes, the cause is another one: stop and report.
- **[A scan just below the limit gets slower.]** The street by about 4 s. Accepted by the user.
- **[A large scan can still crash in theory.]** → The message that asks to try again stays.
