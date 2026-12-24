# Proposal

Tracking issue: #12

## Why

Open3D's surface reconstruction now and then crashes on small scans, for no reason that lies in the scan. The user has to start the command again. With one thread no crash was seen, and on small scans one thread is several times faster as well.

## What Changes

Region: meshing in `docs/arcs/open/scan-to-model/map.md`, only `_poisson` and `_THREADS` in `src/lidar_to_3d/meshing.py`. The map stays as it is. The user approved the fix.

- **The surface of up to 3 million points is built with one thread.** Above that, all threads work as before. What counts are the points of the working cloud, after thinning.
- **No automatic retry.** The message that asks to try again stays, for a crash on a larger scan. None was ever seen there.
- **The tests no longer choose the number of threads themselves.** Those that build a surface now do what a user's small scan does. The test that two runs agree changes the order of the points instead of relying on threads, which could crash it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. No requirement of `pipeline-meshing` names threads or speed. "Runs on the same scan agree" and the scenario "A library crashes" stay true as they are. So the change sets `skip_specs`.

## Impact

- Code: `src/lidar_to_3d/meshing.py`. Tests: `tests/test_meshing.py`. No new dependency, option or message.
- Time: small scans get faster, stone tool 1 by about 8 s and the raccoon by about 9 s. A scan just below the limit can get slower, the street by about 4 s. Larger scans stay the same. `design.md` has the numbers.
- Docs: `design-meshing.md` and `arc.md` of the arc. The parent session writes `docs/HANDOFF.md`.
