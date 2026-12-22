# Design

## Context

Region: ingest, plus the boundary changes of amendment 1 in `docs/arcs/open/scan-to-model/map.md`. The rules are in `design-ingest.md` beside it and are not repeated here. This document says how the code keeps them.

Measured on 2026-12-22 on the sample scan (6.76 GB ASCII, 177,481,850 points), 16 processors, 15 GB of memory, NumPy 2.5.5, with a throwaway version of the design below:

| Measured | Result |
| --- | --- |
| Whole stage | 31 s with the file in the system's cache, 40 s without |
| Of that: count lines, measure, thin, merge, write | 1.4 s (12 s without cache), 10 s, 15 s, 2 s, 3 s |
| Memory, all processes together | 2.1 GB at the peak. It also ran under a hard limit of 6 GB without swap |
| Detail | 18.23 mm and 9.12 mm |
| Points kept | 14,159,117 and 34,556,130 |
| The same counts from a separate C program | 14,159,086 and 34,556,009, which is 0.0004 % apart at most: points on a cube's border |
| Averages of the first 2 million points against Open3D's own thinning | the same cubes at both sizes, positions and colours equal |
| Sums on disk between thinning and merging | 34.9 million rows, 2.2 GB |
| Stress: `--detail 0.002` on the whole church, which keeps 162 and 177 million points | 106 s, 9.1 GB of memory, 11.3 GB on disk |

So 6 GB for the default detail is realistic, with room to spare.

## Goals / Non-Goals

**Goals:**

- One path through the code for every scan: any encoding, with or without colours, small or large.
- Whatever goes wrong, no process and no file is left behind that the user did not ask for.

**Non-Goals:**

- Writing any model file, the transform in a GLB or FBX, and calling the offset file's writer. The export stage does that.
- Which grey a model without colours gets.

## Decisions

### 1. Modules

| Module | Holds |
| --- | --- |
| `ingest.py` | The shapes, `CropBox`, `check_scan`, `check_detail`, `run`, and the rules: measuring, detail, shift, thinning, averaging, messages |
| `ply.py` (new) | The header, and reading the points of a scan in pieces. Knows nothing about thinning |
| `workers.py` (new) | Running a function over many tasks in processes, with Ctrl-C and dead processes handled. Knows nothing about scans |
| `interrupts.py` (new) | What Ctrl-C does, for the whole command |

`ply.py` and `workers.py` belong to the ingest region and are used by nothing else, so no boundary moves. `interrupts.py` belongs to the spine: the command, the pipeline and `workers.py` use it. Ingest, `ply.py` and `workers.py` together in one file would be about 700 lines on three subjects.

Every worker process imports the command's own modules again. So **no module may import Open3D when it is loaded**: it costs 0.4 to 1.2 s and 220 MB per process. `_read_cloud` imports it when called, the type in signatures comes from `TYPE_CHECKING`, and a test keeps it that way for the stages still to come.

### 2. The steps

```
count lines ──> measure ──> decide detail and shift ──> thin each piece ──> merge ──> write
 (ASCII only)   extent                                   sums on disk       averages  clouds
```

1. **Cut** the file into pieces of 16 MB, at line ends in ASCII and between points in binary.
2. **Count** the lines of each ASCII piece. This says which lines are points when faces follow, how many are missing, and the line number for a message.
3. **Measure** each piece: the number of valid and used points, and the extent of both. The valid extent is what the message for an empty box shows.
4. **Decide** edge and shift from the extent of the used points.
5. **Thin** each piece: per fine cube, the sums of its points. Written to disk, divided into buckets.
6. **Merge** each bucket: add the sums of the same cube from all pieces, then divide.
7. **Write** both clouds with their existing `write`.

**Why read the file twice more instead of keeping something.** The detail is known only after step 3. Keeping the parsed points on disk would save 10 s of parsing and cost 4.8 GB of disk for this scan, plus a second format to write and read. Thinning on a guess and correcting it is impossible, because averages for one cube size do not give those of another. Reading again is the same function called again. The map says that ingest makes both clouds in one pass, and step 5 still does.

### 3. Reading ASCII with `np.loadtxt`

The trial used `np.fromstring(sep=" ")`. In NumPy 2.5.5 its text mode is not deprecated, and unreadable text raises `ValueError`. But it sees one stream of numbers, not lines: a line with a value too few followed by one with a value too many goes unnoticed and shifts everything between them. It also returns `[-1.]` for an empty line. `np.loadtxt` on the lines of a piece is as fast (0.12 s against 0.15 s for 425,000 lines), checks the number of columns of each line and reads `nan` and `inf`.

- Call it with `comments=None`, or a `#` would hide the rest of a line, and with `ndmin=2`.
- It skips empty lines. So the number of rows must equal the number of lines, and the number of columns that of the properties.
- Colours must be whole and within their type. As numbers they would pass.
- When a check fails, the piece is halved again and again to find the first bad line. The message gives its number in the file and its text, cut to 80 characters.

A last line without a line end counts as a line. A file cut off inside its very last number cannot be told from a complete one; that is accepted.

**Binary:** a structured dtype made from the header, read per piece with `file.read` and `np.frombuffer`. `np.fromfile` would lose the system's reason for a read error. The file size gives the number of points that are there before anything is read.

Both return the same thing: positions as an n x 3 array of doubles, and colours or `None`.

### 4. What the header must say

`Header` keeps the encoding and, for each property of a point, name and type. All names of the number types count, such as `float` and `float32`. `check_scan` refuses, besides what it refuses now: an unknown type, an element or a property listed twice, points that are not the first element, a list among the properties of a point, and colours that are incomplete or of another type. A list makes points different in size, so a binary file could not be cut into pieces.

`check_scan` returns the header, and `ingest.run` calls it again, so the stage also refuses a bad scan when it runs alone.

### 5. Numbering the cubes

The grid starts at the smallest used coordinate on each axis. With `half` as the edge of the fine cubes, `fine = floor((position - low) / half)` and `coarse = fine >> 1`. The key is the number of the coarse cube times 8, plus which of its eight fine cubes it is:

```
key = ((cx * ny + cy) * nz + cz) * 8 + (fx & 1) * 4 + (fy & 1) * 2 + (fz & 1)
```

- `key >> 3` is the coarse cube, so the coarse sums come from adding up the fine ones. One sort serves both clouds, and a scan without colours takes the same path.
- **64-bit signed integers are enough**, because `--detail` below a millionth of the longest side is refused: at most 1,000,001 cubes per axis, so the key stays below 8.1e18, and the limit is 9.2e18. The refusal costs nothing useful. At that ratio a single-precision position is exact to 1/16 of a cube, and finer cubes would be filled with rounding errors.
- The default detail needs 36 bits plus 3.
- If all points lie in one place, the longest side is 0. Any edge gives one cube then; use 1 m.

### 6. Averages

For each cube, a row of doubles: the sums of x, y, z, the sums of red, green, blue when there are colours, and the count.

- Positions are summed **from the corner of their coarse cube**, not from zero. The sums stay small, so nothing is lost on a scan 4100 km from zero or in a cube with millions of points.
- Colours are summed in the scan's own unit. The average is scaled to 8 bits and rounded once, at the end.
- Doubles hold whole numbers up to 9e15 exactly, so no count or colour sum can overflow. 32-bit integers could: 17 million points of white are enough.
- The result is corner minus shift plus average, turned into single precision last.

### 7. Buckets

Sums of one cube can come from any piece. Each thinned piece is divided into buckets by its coarse cube, so a bucket can be merged alone and one process never needs more than one.

- The number of buckets is the number of used points divided by 500,000, rounded up. That bounds a bucket even when thinning removes nothing.
- The bucket comes from the coarse cube's number multiplied by 0x9E3779B97F4A7C15 in unsigned 64-bit arithmetic, from its upper bits. The plain remainder would put a whole floor into one bucket whenever the number of layers and of buckets share a factor.
- One file per piece, its rows sorted by bucket, and the table of where each bucket starts goes back to the main process. No two processes write to one file.
- The files are in a temporary folder inside the working folder, which ingest deletes itself. So with `--keep-work` only the clouds stay.

Points come out ordered by bucket, then by cube. No later stage depends on an order, and it is the same on every run.

### 8. Processes, Ctrl-C and errors

`workers.py` wraps `ProcessPoolExecutor` with the start method `spawn`, one process per usable processor (`os.process_cpu_count()`). A plain pool was tried and is not enough. Interrupted at random moments, it printed up to 15 tracebacks from its processes, and twice it hung for good. What the wrapper does, each point tried with interrupts every 40 ms over the first second and later:

1. **The processes never see Ctrl-C.** The terminal sends it to all of them. The main thread blocks SIGINT with `signal.pthread_sigmask` while it submits tasks, because the pool starts its processes then, and they inherit the block.
2. **The main process notes Ctrl-C instead of being torn out of the pool's code.** While the pool exists, `interrupts.held()` sets a flag on SIGINT. The flag is checked after each result and raises `KeyboardInterrupt` there. At the end, a noted Ctrl-C is handed to the handler from before, the one under "Only the first Ctrl-C counts". Blocking the signal in the main thread alone is not enough: NumPy's own threads would receive it.
3. **Leaving always means `shutdown(cancel_futures=True)`,** which waits for the pieces in progress. In the trial that took 0.1 to 1.2 s, also with Ctrl-C pressed twice. Only then does the pipeline delete the working folder, so no process writes into it any more.
4. **When the main process is killed,** the others end: a thread in each waits for `multiprocessing.parent_process()` and calls `os._exit`. Without it they would wait for work forever. The working folder stays in this case, as already accepted for `kill`.
5. **When a process is killed,** `BrokenProcessPool` becomes a `LidarTo3dError` that names memory as the likely reason. `multiprocessing.Pool` would wait forever here.

**Only the first Ctrl-C counts, for the whole command.** The first version put Python's own handler back when the pool was gone. That one raises for every press, so a later one broke off the deletion of the working folder, or ended the process with a traceback or with SIGINT's exit code while it printed its message or shut down. With presses until the process was gone, all of 25 runs ended wrongly, 22 of them with the working folder left behind. Now `interrupts.once()` is in force from the start of the command to its end:

- The first press raises `KeyboardInterrupt`; later ones do nothing. The clean-up needs no protection of its own.
- When the model is complete, or the outcome has been told, `disarm()` makes a first press come too late as well.
- The installed command is `cli.command`. It ends with SIGINT ignored by the system, because Python drops handlers written in Python before the process is gone. `cli.main`, which can be called as a function, puts the handler from before back instead.
- Making the working folder is held as well, so that a press cannot come between the folder and its name.
- SIGTERM and SIGQUIT (Ctrl-\) are untouched, so a clean-up that hangs can still be stopped.
- A command started with SIGINT ignored, as a shell does for a job in the background of a script, goes on ignoring it.

Results are taken in the order of the tasks, so of several damaged places the first is reported, on every run.

**A single task runs in the main process.** So a scan of up to 16 MB starts no processes. That is right for the user and keeps the tests fast.

**Errors of the operating system.** Reading the scan and writing files are wrapped where they happen, by `explained()` in `__init__.py`, which turns `OSError` into a `LidarTo3dError` with the path and the system's reason. `ndarray.tofile` loses the reason on a full disk ("3000000 requested and 0 written"), so arrays are written with `file.write(array)`, also in `meshing.py`.

### 9. What is printed

```
Running ingest
Counting the points: 100 %
Measuring the scan: 100 %
The scan has 177,481,850 points. The part used is 72.93 x 72.57 x 29.53 m.
Detail: 0.0182 m
Thinning the scan: 100 %
Kept 14,159,117 points for the shape and 34,556,130 for the colours.
```

The detail is in metres with three significant digits, so it can be passed to `--detail`. Lines for skipped points, points outside the box and missing colours appear only when they apply. The percentage of thinning also covers merging. In a terminal it is updated in place. Otherwise there is a line for every tenth.

### 10. The boundaries after amendment 1

| Function | Signature |
| --- | --- |
| `ingest.run` | `(scan, crop, detail, work) -> tuple[WorkingCloud, ColourCloud \| None]` |
| `export.run` | `(surface: TexturedMesh \| Mesh, shift, move_to_origin, work, name) -> Model` |
| `pipeline.run` | `(scan, output, crop=None, detail=None, move_to_origin=False, keep_work=False)` |

The pipeline reads the shift from the working cloud. `meshing.run` and `texturing.run` keep their signatures.

**One place for the model's files.** `Model` becomes `Model(path, textured, move_to_origin)`:

- `ModelFormat` gains `FBX` and the property `has_transform`: true for GLB and FBX, false for OBJ.
- `Model.offset_file` is `None` when the format has a transform and `move_to_origin` is off, and the path otherwise. **Nothing else decides this.** `Model.files` uses it, and so will export, to choose between the transform and the file.
- The check before the run uses `Model(output, textured=True, move_to_origin=...).files`. That is every file the model could have, because the texture only adds one.
- `Model.write_offset(shift)` writes the offset file. It is defined and tested here and called by export later.

```json
{
  "offset": [500040.0, 4100030.0, 812.0],
  "note": "In metres, along the scan's axes with Z up. Scan position = model position, read with Z up, plus the offset."
}
```

A grey OBJ keeps its MTL file. That is where the grey is written down, whichever export chooses. Without it every viewer would pick its own.

### 11. A working folder that cannot be deleted

`_working_folder` catches `OSError` when it deletes the folder and prints the path and the reason to stderr. It raises nothing, so a finished run still ends with "The model is ready" and 0, and a failed one with its own message and 1. After Ctrl-C the same line appears if the folder is still there.

### 12. Proof that the averages are right

| Check | Where | Independent because |
| --- | --- | --- |
| Cubes worked out by hand: one, two and three points, on borders, with colours | CI | the expected values are in the test |
| Random points against a reference in the test: a loop over the points with `Fraction` and a dictionary | CI | plain Python, exact, no arrays, keys or buckets |
| The same reference with pieces of a few hundred bytes and buckets of a few points | CI | cubes are spread over pieces and processes |
| The first 2 million points of the church against Open3D's `voxel_down_sample_and_trace` with the same origin and edge | by hand | other code for reading and for thinning |
| Point counts of the whole church against the C program's | by hand | other language, other numbering |

The random points include a set at survey coordinates and one with many points per cube. To make both agree on every border, coordinates are multiples of 1/1024 and the longest side is 125 m, so that the edges are 1/32 and 1/64 m and nothing is rounded.

### 13. Tests: small in CI, the real scan by hand

The size of a piece and of a bucket are module constants, `ply.PIECE_BYTES` and `ingest.POINTS_PER_BUCKET`. Tests lower them to drive a few hundred points through many pieces, buckets and processes. Tests that need no processes keep to one piece.

Ctrl-C, a killed command and a killed process are tested with real processes: the test starts the command in its own process group, sends the signal once progress appears, and then requires that the group is empty. That later presses change nothing is tested without timing: `tests/press_ctrl_c.py` runs the command and presses Ctrl-C from inside, each time it deletes a folder, writes its message, runs its exit functions or has its modules cleared.

`tests/check_sample_scan.py <scan>` checks the real one. It is a script, not a test: pytest does not collect it, since the file is 6.76 GB and not in git, and the local gates promise to leave no test out. It runs the installed command with `--keep-work`, adds up the memory (PSS) of all its processes ten times a second, and fails when:

- the command does not stop at meshing with exit 1
- it takes more than 120 s, or more than 6 GB
- a cloud's point count is more than 0.01 % from the C program's
- the shift is not -4 -7 -54
- the comparison with Open3D differs by more than 0.01 mm or one colour step

PSS counts memory shared between processes once. The time limit catches a regression, it is not a promise to the user.

## Risks / Trade-offs

- [A very fine `--detail` on a large scan keeps nearly all points: 9.1 GB of memory and 11.3 GB of disk for the church at 2 mm] → Accepted. Memory follows the points kept, as the rule says, and meshing could not use that many anyway. A full disk or a killed process gives a message.
- [ASCII is read three times, which hurts on a slow disk] → Accepted. The count is needed for damaged files and line numbers. The system's cache usually serves the later passes.
- [The scan changes while it is read] → Not detected in general. A file still being copied is normally caught, because points are missing.
- [`np.loadtxt` accepts something a PLY should not have, or the other way round] → The tests list what is accepted and refused, so an update of NumPy that changes it shows.
- [The signal handling depends on `ProcessPoolExecutor` starting its processes when tasks are submitted] → The Ctrl-C test fails if that changes with a new Python.
- [One stray point makes the detail coarse] → The rule in `design-ingest.md`: the printed size shows it.
