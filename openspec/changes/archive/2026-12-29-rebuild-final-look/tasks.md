# Tasks

Baseline: the branch starts at `580fef1` with the finished church, and there are no known failures.

**Owner of both groups: `modeller`.** One agent does everything, so nothing is handed over. The parent looks at the pictures after group 2.

**The values are already chosen**, in [design.md](design.md), with the pictures that show why. Do not try them again. The trial pictures are in `out/church/plan-look/`; the new ones should look like `new-*.png` there.

**Heavy commands** (`build`, `film`, tests with Blender) run one at a time, with the lock that the parent names.

**Little testing**, as the user wants it: one test for each new behaviour. No check of the church, as long as task 2.2 finds its shape unchanged. Nobody runs the gates by hand; the hook before the push does.

## 1. Sun, floor, cameras, large pictures (`modeller`, about 1 hour)

- [x] 1.1 Write the tests in `tests/test_rebuild_film.py`: the mirrored picture of a camera with its own sun, marked `blender`; a sun of 0, 0 is refused; the size and the name of a large picture. Replace `test_the_floor_begins_at_the_lower_edge_and_levels_out` by one for the plane and the strip on the uneven ground, and correct the cameras in `test_the_nine_cameras_of_the_church`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py -k "sun or floor or large or nine"` fails in these, and in no other test.
- [x] 1.2 Build them (design 1, 2, 3 and 5): `sun` for a film camera, the plane with its strip in place of the floor that levels out, `film --large`, and the values of the four cameras in `building.toml`. Take out what the old floor needed and nothing uses any more. Correct the comments that say how the floor runs and where the sun stands.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py tests/test_rebuild_drawings.py` passes, and `nix develop --command pyright` and `nix develop --command ruff check src rebuild tests` are clean.
- [x] 1.3 Describe `sun`, `--large` with its measured times, and the new floor in `rebuild/README.md`. Commit.
  Verify: `grep -n "large\|sun = \|plane" rebuild/README.md` finds all three, and `git status --short` is empty.

## 2. Colours and the last pictures (`modeller`, about 1 hour)

- [x] 2.1 Put in the four colours of design 4.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py tests/test_rebuild_worn_plaster.py` passes.
- [x] 2.2 Keep a copy of `out/church/church.npz`, then build twice, the only time in this change. Compare every array of the new file with the copy.
  Verify: `nix develop --command uv run python -m rebuild build --twice` finds no difference, and `numpy.array_equal` is true for each array of both files.
- [x] 2.3 Draw all nine cameras in the afternoon, and *belfry* and *back-right* in the overcast light as well. Look at each picture in full size, beside the scan for the four colours. Work in at most one round of corrections, and draw only what it touches. A colour may move a little; light, floor and cameras stay as chosen.
  Verify: `nix develop --command uv run python -m rebuild film --light afternoon` draws them. In *main*, *straight-on* and *door* the mean of each square of 10 pixels on the church lies within 3 of 255 of the picture in `out/church/surroundings/g6/`. The report says for each of the nine in one sentence what is still weak.
- [x] 2.4 Draw all nine large in the afternoon, and look at each.
  Verify: `nix develop --command uv run python -m rebuild film --light afternoon --large` writes nine pictures of 3840 by 2160 in `out/church/film/`, and the report has their paths and how long they took.
- [x] 2.5 Write into `docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md`, dated: the floor, the four suns, both cameras and the four colours, with what lost and why. Say at each point of "For the final look" how it ended, and correct the tables and sentences there that no longer hold. Commit.
  Verify: `node scripts/check-arc-status.mjs` passes, `git diff --stat origin/main -- src pyproject.toml uv.lock` prints nothing, and `git status --short` is empty.

## Workflow follow-up

- The parent shows the user the nine large pictures. The user judges the finished church by them.
- The archive step notes in `arc.md` that the final look is built and waits for that judgement.
- Before the worktree is returned, the parent copies `film/`, `plan-look/`, `church.blend`, `church.json` and `church.npz` of the output folder to `out/church/` of the main checkout.
