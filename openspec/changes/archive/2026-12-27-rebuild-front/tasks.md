# Tasks

Baseline at `dfee269`, run on 2026-12-26: `sh scripts/project.sh gates` is fully green, 1,798 passed in 12 min 47 s with this plan's measurements running beside it. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The gates" are `sh scripts/project.sh gates`. "The output folder" is `out/church/` of the worktree. It holds the blueprint; if that is missing, stop and say so. Pictures from planning are in `out/church/plan/`. `data/` and the main checkout are read only.

**Owners:** groups 1 and 8 are for `apply`, groups 2 to 7 for `modeller`, one group at a time. An owner stops at the end of its group, commits and reports. After each of groups 2 to 7 the parent session looks at the pictures, hands weak work back or gives out the next group.

**Nobody asks the user anything** (design 1). Decide by the scan and the agreed design, and write the decision and its reason into the report.

**While the front is unfinished** `check` ends with 1, because entries are missing. The Verify of groups 2 to 5 says which lines have to be right. Each of these groups also ends with `uv run python -m rebuild build --twice` without a difference, a clean `ruff` and `pyright`, and the triangles of each new part in the report.

**What CI cannot prove:** it has no Blender, no scan and no GPU. It sees the tools and that the scripts can be read, and nothing of how the front looks or how near it is to the scan. These proofs exist only on this machine, and the pull request says so.

## 1. Tools and documents (`apply`)

- [x] 1.1 Add a short dated note, 2026-12-26, to the arc's documents (design 1). In `map.md`, "Design sittings": the regions have no sitting any more; the plan and `modeller` decide by the scan and the agreed design, and the user sees the result. In `design-look.md`, point 4 of "The worn condition" and the row on a dark spot in "Played through": in doubt a mark is not copied as something that it may not be; `modeller` decides, records it as *partly seen* or *invented*, and lists it in the report. Leave `amendments` at 0 and `docs/arcs/README.md` as it is.
  Verify: `grep -rn "the user is asked" docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md` prints nothing, `node scripts/check-arc-status.mjs` passes, and `git diff dfee269 -- docs/arcs/README.md` is empty.
- [x] 1.2 Write tests for a region with several files in `tests/test_rebuild_assembly.py`, one for each scenario of `rebuild-assembly`: another region reads a file of `front/`, a file of `front/` reads the towers, the kit reads one.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py -k imports` fails, because only the regions' own scripts are read today.
- [x] 1.3 Let `imports_between_regions` and `imports_of_regions` in `rebuild/assembly.py` read a region's folder as well (design 3).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py` passes.
- [x] 1.4 Write tests for the key `runs`: *down* without it, *across*, another word refused, refused on a crack and a repair, in `tests/test_rebuild_outlines.py`; its words pinned in `tests/test_vocabularies.py`. Marked `blender`: the value on the mesh in `tests/test_rebuild_marks.py`; and in `tests/test_rebuild_assembly.py` a mark that is handed over below its wall with the wall's entry, which keeps its own *seen* and is no second thing for the check.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_outlines.py tests/test_vocabularies.py tests/test_rebuild_marks.py` fails on `runs`. The test on the entry passes at once, because it pins what the build does today; it fails when the mark is handed over without a parent.
- [x] 1.5 Read `runs` in `rebuild/outlines.py` and store it on the mesh in `for_blender/marks.py` (design 5). The kit reads the value in group 6.
  Verify: the command of 1.4 passes, and `nix develop --command uv run python -m rebuild samples --only white-plaster --twice` finds no difference.
- [x] 1.6 Write tests for `check --region` in `tests/test_rebuild_checks.py`, one for each scenario of `rebuild-checks`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py -k region` fails, because the option does not exist.
- [x] 1.7 Write `check --region` (design 7). Compare it with the full check on the church as it is.
  Verify: the command of 1.6 passes. `nix develop --command uv run python -m rebuild check --region front --without-pictures` prints 6,318,851 points, a median of 1.9 cm and 52 % for the rough front, as the full check did while planning. Quote its time next to 7 min 7 s.
- [x] 1.8 Write tests for `film` in `tests/test_rebuild_film.py`: `--kelvin` with its names of files, refused with the overcast light and outside of 2000 to 10000; `--scan`, and its refusal without a blueprint; the framing, calculated from the volumes and the cameras as in the scenario of `rebuild-film`; the new values of the three cameras. Marked `blender`: a cooler sun is less red and throws its shadow to the same place; the scan of the small house from a film camera has its corner within 5 pixels.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py` fails on the new tests.
- [x] 1.9 Write `--kelvin` and `--scan`, put one constant of 3700 K in place of the sun's colour, and frame the three cameras (design 8 and 9). Correct the table of the cameras in `design-look.md` with a dated line.
  Verify: the command of 1.8 passes. Draw `nix develop --command uv run python -m rebuild film` before and after for the camera *right-side*, whose framing stays: no pixel of the late afternoon differs by more than 4 of 255 on average. Look at *main*, *straight-on* and *door*: nothing is cut off.
- [x] 1.10 Describe the new options, the key `runs`, marks without an entry and the folder of a region in `rebuild/README.md`. Draw the scan from *main*, *straight-on* and *door* for the next groups. Run everything, commit and report that group 2 is for `modeller`.
  Verify: the gates exit 0, each new option is in `--help`, `nix develop --command uv run python -m rebuild film --scan --only main straight-on door` writes three pictures, and `git status --short` is empty.

## 2. Volumes and large shapes (`modeller`)

- [x] 2.1 Go over the front in close views, from the ground to the cross, and compare with entries 1 to 38. Name what the list does not have. A thing gets the next free number at the end with a note, a mark is kept for group 6 (design 1). Look at the foot of the gable at z 11.85 to 12.1, which stands forward by some 5 cm, and at the thin slab on the left platform.
  Verify: the report lists every find with a picture and what became of it, `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_parts.py` passes, and `git diff dfee269 -- rebuild/church/parts.toml` neither changes `reviewed` nor an old number.
- [x] 2.2 Measure the seams of design 2 in sections at both ends of the front, and correct and complete `rebuild/church/volumes.py`. The rough shapes follow. Adapt the tests that compare them, first.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py` passes, and the report has a table with the old and new value of each shared number and the section that it comes from.
- [x] 2.3 Build the wall with its measured uneven face and the holes for door and windows, the band, the narrow moulding, the fields, the large cornice and its top (1, 2, 25 to 27, 29), with the kit's materials, without lines and marks.
  Verify: `nix develop --command uv run python -m rebuild section --of both` at x -6.5, -2, 2 and 6.5 and at z 3, 5 and 9 shows both lines within 2 cm. The report names the largest gap in each.
- [x] 2.4 Build the gable wall with both faces and its outline, the platform with its fall, and the steps with round corners (4, 6, 30), still without cover, moulding and railings.
  Verify: `section --of both` with `nix develop --command uv run python -m rebuild` at x 0, 3 and -6, and at z 0.3 and 0.6 for the corners of the steps, shows both lines within 2 cm.
- [x] 2.5 Check the large shapes, look at the pictures of all three framed cameras in grey, overcast and late afternoon beside the scan, and go through the table of design 13. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region front` lists entries 1, 2, 4, 6, 25, 26, 27, 29 and 30 as ok, and no thin surface of theirs as failed without a reason that the report explains. The report quotes median and share, and names what is still missing from them.

## 3. Gable, clock and cross (`modeller`)

- [x] 3.1 Build the arch moulding with its ledge and its broken part, and the cover along the scrolls (31 to 33). Trace the scrolls in a view of at least 400 pixels for each metre, left and right on their own.
  Verify: `nix develop --command uv run python -m rebuild view --of rebuild --side front --box -7.6 -0.9 11.9 7.8 1.0 19.3 --scale 140` beside `blueprint/views/front-gable-colour.png`: no part of the outline is more than 3 cm off, measured at ten places that the report lists.
- [x] 3.2 Build ring, plate, dial, numerals, hands, both holes and the cross (34 to 38). The dark shape below the hands is their shadow and is not built. (Built without the holes: entry 37 is now left out, for the reason in its note.)
  Verify: a view of 500 pixels for each metre of the clock beside the scan, with `nix develop --command uv run python -m rebuild view`: all twelve numerals and the time are the same.
- [x] 3.3 Check, look from *main* and *straight-on* and from the air, where the back of the gable and the roof behind it are seen, and go through the table of design 13. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region front` lists entries 30 to 38 but 37, which is left out, as ok, with every thin surface of theirs ok or explained.

## 4. Door and windows (`modeller`)

- [x] 4.1 Build the sandstone frame with band, keystone and sill, the posts, the board, the fan with purple, blue and grey panes, the year, and both closed leaves (10 to 17). The measures of the leaves are in `design-look.md`, their lines in the sample *main-door-leaf*. (Built without the posts: entry 14 is now left out, for the reason in its note.)
  Verify: `nix develop --command uv run python -m rebuild view --of rebuild` of the door beside the scan at 300 pixels for each metre, and of the year at 1500. The report says for each entry what is measured and what is invented.
- [x] 4.2 Build the three windows with frames, balconies, spouts and hooks (19 to 24), each measured on its own. Begin with the call of the sample *front-window*.
  Verify: the report has the measures of all three next to each other, and a view of each beside the scan, made with `nix develop --command uv run python -m rebuild view`.
- [x] 4.3 Check, look from *door* and *main*, and look on purpose for light between leaves, frames and wall. Go through the table of design 13. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region front` lists entries 10 to 17 but 14, which is left out, and 19 to 24 as ok. In a picture of the door in the late afternoon no pixel between the leaves is lighter than the leaf beside it.

## 5. Steps and railings (`modeller`)

- [x] 5.1 Give the steps their worn edges and hollow treads and the platform its edges and its thin slab (4, 6). No outer edge is sharper than 3 mm.
  Verify: `section --of both` with `nix develop --command uv run python -m rebuild` at x -3, 0 and 3 shows each tread and riser within 2 cm.
- [x] 5.2 Build both railings with their tubes, foot plates and bolts, and the crossing bars (8, 9), after design 4.
  Verify: `nix develop --command uv run python -m rebuild film --only main straight-on door`: at full size the bars show no stripes in *main* and *straight-on* and single bars in *door*. The report shows a cut-out of each.
- [x] 5.3 Check, look from *door*, and go through the table of design 13, above all for feet that float. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region front` lists all entries but 3, 5, 7 and 28 as ok.

## 6. Marks (`modeller`)

- [x] 6.1 Write tests, marked `blender`: in `tests/test_rebuild_plaster.py` a stain that runs across has level streaks and one without `runs` upright ones; in `tests/test_rebuild_kit.py` cement shows each kind of mark, and none without outlines.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_plaster.py tests/test_rebuild_kit.py` fails on them.
- [x] 6.2 Let the plaster read `runs` and the cement read marks (design 5). Correct the smears of the sample *white-plaster*, and add a sample of worn cement at the left end of the platform.
  Verify: the command of 6.1 passes, `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and the pictures of both samples stand beside the scan in the report.
- [x] 6.3 Trace the files of design 5 for platform and steps, and put them on (5, 7, and what has no entry). Leave out people, shadows and borders between photos.
  Verify: `nix develop --command uv run python -m rebuild outlines` for each file draws them over the scan. The report counts them, says which are in doubt and what was decided, and which shadows were left out.
- [x] 6.4 The same for wall, gable, cornice and its top (3, 28, 29 and what has no entry).
  Verify: as 6.3, with `nix develop --command uv run python -m rebuild outlines`.
- [x] 6.5 Score the lines of wall and gable, each measured with how clear it is, and lay the tones of the wall by hand (design 6).
  Verify: `nix develop --command uv run python -m rebuild view --of rebuild` of the wall beside the scan: the lines lie within 2 cm at five places that the report lists.
- [x] 6.6 Check the whole region, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region front` ends with 0, and each reason in `rebuild/church/reasons.toml` names what in the scan causes it. `nix develop --command uv run python -m rebuild build --twice` finds no difference, and the front has at most 500,000 triangles.

## 7. Rounds (`modeller`)

- [x] 7.1 Draw *main*, *straight-on* and *door* overcast and at 4300 K, look at each in full size and beside the scan from the same camera, and work in rounds as in design 13. Keep the pictures of each round in `out/church/rounds/`.
  Verify: `nix develop --command uv run python -m rebuild film --only main straight-on door --light overcast` and `--kelvin 4300` after each round. The report has a table with the rounds: the three worst faults, what was changed, and what is left. It answers for each row of design 13 what was found.
- [x] 7.2 Look at *right-side*, *belfry* and *air* as well: nothing of the front floats, gapes or shows a hollow there.
  Verify: `nix develop --command uv run python -m rebuild film --only right-side belfry air`, and the report says what is seen of the front in each.
- [x] 7.3 Say in one sentence for each of the three pictures whether it would be taken for a photo at first sight, and if not, what exactly prevents it and which later step brings it. List what is invented, what was in doubt and what was decided. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region front` still ends with 0, `build --twice` finds no difference, the front has at most 500,000 triangles, and `git status --short` is empty.

## 8. Limits, candidates of light, whole-change check (`apply`)

- [x] 8.1 Run the full check and write down its time and peak memory. Look at the limits as in design 10, points 1 and 2, with the table of measured values, also without entry 1.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0 within 15 minutes and 10 GB, `check` then draws the pictures, and the report has the table.
- [x] 8.2 Build in the four faults of design 10, one after the other, check, and take each out again.
  Verify: `nix develop --command uv run python -m rebuild check --region front` ends with 1 for each of the four and names the right entry or region. Afterwards `git diff --stat` is empty.
- [x] 8.3 Decide by point 4 of design 10, and write a dated entry with the values into `design-blueprint-and-checks.md`. If a limit changes: first a test with its new border, then the code, then the delta of `rebuild-checks` in this change.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_thin.py` and `openspec validate rebuild-front --strict` pass, and the entry quotes the values of 8.1 and 8.2.
- [x] 8.4 Draw the three candidates of warmth from *main* and *straight-on*, and one sheet with all six for the user, 1080 pixels wide. Measure the blue, the white and the red as in design, Context. Write a dated entry into `design-look.md` with the values, the recommendation and that the user chooses after the towers. The recorded warmth stays.
  Verify: `nix develop --command uv run python -m rebuild film --only main straight-on --kelvin 3700 4300 5000` writes six pictures, the red wall is deeper in colour than in the overcast light in all of them, and `git diff dfee269 -- rebuild/for_blender/pictures.py` shows one temperature and no second light.
- [x] 8.5 Write one test, marked `blender`, in `tests/test_rebuild_church.py`: the real church builds, the front is not rough, each of its entries that are built has as many things as places, every part has a material, and the front has at most 500,000 triangles. It needs no scan.
  Take the front out of `test_the_empty_regions_of_the_church` in `tests/test_rebuild_assembly.py`, which builds the church's regions with the volumes of the small house and expects all of them to be empty. (Added on 2026-12-26 by `apply`: it fails from group 2 on, and no task named it.)
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_assembly.py` passes. The new test fails while one hook is left out, and while the limit in the test is 1,000.
- [x] 8.6 Go through every scenario of this change's specs and name the test that asserts it. Say in the report which requirements only this machine has proven.
  Verify: the report lists each line that `grep -rn "#### Scenario" openspec/changes/rebuild-front/specs` prints, with its test.
- [x] 8.7 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped, `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, and `git diff --stat dfee269 -- src pyproject.toml uv.lock` prints nothing.

## Workflow follow-up

- Before the worktree is returned, the parent copies `film/`, `rounds/`, `outlines/`, `samples/`, `church.blend` and `checks.json` of the output folder to `out/church/` of the main checkout.
- The parent merges without asking once all checks on GitHub are green, as `arc.md` says.
- The archive step notes in `docs/arcs/closed/2026-12-29-agent-rebuild/arc.md` that the front is built, and makes the towers the next step. "Front and towers, judged by the user" stays open. `amendments` stays 0.
- `rebuild-towers` draws the candidates of warmth again with finished towers. After the user's choice it changes the one constant.
- The page is made with `--since` when the user sees front and towers, so that they see new or corrected entries as cards.
