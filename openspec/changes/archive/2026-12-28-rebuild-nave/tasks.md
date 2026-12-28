# Tasks

Baseline: the branch starts at `997bb91`. That is `ba05617` with the first group of `rebuild-towers`, which ended with `sh scripts/project.sh gates` at 0. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The gates" are `sh scripts/project.sh gates`. "The output folder" is `out/church/` of the worktree. It holds the blueprint; if that is missing, stop and say so. What planning left is in `out/church/plan-nave/`: proposed outlines, tables of roof heights, pictures and two trial scripts. The scan and the main checkout with its `out/` are read only.

**Two changes run at once.** Design 3 says who owns which file. Heavy commands (`check`, `film`, `samples`, `build`, `page`, tests with Blender, the gates) run one at a time over both changes, with the lock that the parent names. Never hold it while thinking.

**Owners:** groups 1, 8 and 10 are for `apply`, groups 2 to 7 and 9 for `modeller`, one group and one agent at a time in this change. An owner stops at the end of its group, commits and reports. After each group of `modeller` the parent session looks at the pictures, hands weak work back or gives out the next group.

**Nobody asks the user anything** (design 1). Decide by the scan and the agreed design, and write the decision and its reason into the report. A number of the towers that seems wrong is reported to the parent and not changed.

**Every group of `modeller` ends the same way:** `nix develop --command uv run python -m rebuild build --twice` finds no difference, and `ruff`, `pyright` and the tests of the files it touched are clean. The full gates run only in group 10. The report shows close pictures beside the scan from the same place, the triangles of each new part, and what is invented, in doubt and decided. It says for each row of design 13 and of the front's design 13 what was found.

**While a region is unfinished** `check` ends with 1, because entries are missing. The Verify of groups 2 to 7 says which lines have to be right.

**What CI cannot prove:** it has no Blender, no scan and no GPU. It sees the tools and that the scripts can be read, and nothing of how these regions look or how near they are to the scan. These proofs exist only on this machine, and the pull request says so.

## 1. Tools, kit, cameras and map (`apply`)

- [x] 1.1 Amend the map as design 2 says: a dated entry under `Amendments` in `map.md` with what was wrong, the new rule and the reason, a pointer to it at decision 7 and at the order, and `amendments: 1` in `arc.md` with the user's decisions of 2026-12-27. Do not touch `docs/HANDOFF.md`.
  Verify: `node scripts/check-arc-status.mjs` passes, and `grep -n "2026-12-27" docs/architecture/church-rebuild.md` shows the entry and both pointers.
- [x] 1.2 Write tests that hold the search for the nearest surface to its present result, in `tests/test_rebuild_checks.py`: a wall with many small marks, a point near the shared edge of two parts, and points far away give the same place, part and distance as a plain search over all triangles. Add one that fails while a search measures more than a tenth of the triangles in its lists on the marked wall.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py -k search` fails only on the number of measured triangles.
- [x] 1.3 Make the search faster and its lists smaller (design 8), in `rebuild/surface.py`. Keep `checks.json` of a full check from before.
  Verify: the command of 1.2 passes, `nix develop --command uv run python -m rebuild check --without-pictures` writes a `checks.json` that `cmp` finds equal to the kept one, and the report quotes time and peak memory before and after.
- [x] 1.4 Write tests for the mean surface, one for each scenario of its two requirements in `rebuild-checks`, in `tests/test_rebuild_checks.py` and `tests/test_rebuild_assembly.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_assembly.py -k mean` fails.
- [x] 1.5 Let a part state its mean surface, keep it beside the part in `church.npz`, and measure distance and thin surfaces against it (design 5).
  Verify: the command of 1.4 passes, and `nix develop --command uv run python -m rebuild check --region front --without-pictures` still gives the front its median of 0.095 cm.
- [x] 1.6 Write tests, marked `blender`, for tiled roofs with heights and for single light tiles, one for each scenario of `rebuild-kit`, in `tests/test_rebuild_kit.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py -k "sagging or light_tile"` fails.
- [x] 1.7 Give `tiled_roof` heights, light and dark places, eight places across a tile and its mean surface (design 5). Add a sample of a sagging roof with two light tiles.
  Verify: the command of 1.6 passes, `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and the picture of the approved roof sample lies beside the old one in the report, without a difference that one sees.
- [x] 1.8 Write tests, marked `blender`, for low walls with piers and a corner block, in `tests/test_rebuild_kit.py`: they have the asked size within 1 cm, follow a line of measured heights, and refuse a pier that is wider than its wall is long.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py -k low_wall` fails.
- [x] 1.9 Write that builder in a new file of the kit, with a sample of a stretch of the nave's right side.
  Verify: the command of 1.8 passes, and `nix develop --command uv run python -m rebuild samples` draws the new sample.
- [x] 1.10 Write tests for closed rooms, one for each scenario of *A closed room is closed*, in `tests/test_rebuild_checks.py`, and one that the church records three rooms.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_church.py -k room` fails.
- [x] 1.11 Read rooms from `building.toml`, check them (design 7), and show the result in the report, the summary and the page. Record the three rooms of the church.
  Verify: the command of 1.10 passes, and `nix develop --command uv run python -m rebuild check --without-pictures` measures all three rooms without a ray that leaves.
- [x] 1.12 Change the test of the film cameras in `tests/test_rebuild_film.py` to nine, and add one that traces the rough church from the three new ones, as `rebuild-film` asks.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py -k "cameras or every_side"` fails.
- [x] 1.13 Record the three cameras of design 10, with a dated entry in `design-look.md`.
  Verify: the command of 1.12 passes, and `nix develop --command uv run python -m rebuild film --scan --only left-side back-right back-left` shows the church in each. What hides it are trees that stand only in the scan, and never more of it than at the approved *right-side* (24 %).
- [x] 1.14 Describe mean surfaces, rooms, heights of roofs and the new cameras in `rebuild/README.md`, and the first two in a dated entry of `design-blueprint-and-checks.md` with the numbers of design 5, 7 and 8.
  Verify: `grep -n "mean surface\|room" rebuild/README.md docs/arcs/closed/2026-12-29-agent-rebuild/design-blueprint-and-checks.md` finds both in each.
- [x] 1.15 Run what was touched, commit, and report that group 2 is for `modeller`.
  Verify: `nix develop --command uv run pytest -k rebuild` passes, `nix develop --command pyright` and `nix develop --command ruff check src rebuild tests` are clean, and `git status --short` is empty.

## 2. List, seams and large shapes of both regions (`modeller`)

- [x] 2.1 Go over both regions in close views and views of the points, and compare with their entries. Name what the list does not have, such as cables, hooks and pipes. A thing gets the next free number from 260 on (224 since the merge in 8.1) with a note, a mark is kept for its wall. Settle what is on the building and what is only in the scan (design 1).
  Verify: the report lists every find with a picture and what became of it, `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_parts.py` passes, and `git diff 997bb91 -- rebuild/church/parts.toml` changes neither `reviewed` nor an old number.
- [x] 2.2 Measure walls, roofs and each seam of design 6. First adapt the tests that compare the volumes, then correct the numbers and rough shapes of nave and wing in `rebuild/church/volumes.py`, and nothing of the towers.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py` fails before the volumes change and passes after it. The report has a table with the old and new value of each number and the section that it comes from.
- [x] 2.3 Write the test that left and right share no table, mirrored or not (design 4), and take both regions out of `test_the_empty_regions_of_the_church` in `tests/test_rebuild_assembly.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k share` fails while one table is copied, and passes with the measured ones.
- [x] 2.4 Build the large shapes of both regions: all walls with the holes for windows and doors, cornices, low walls, and all roof slopes with their heights and tiles (81 to 83, 104, 105, 108, 119 and the other walls, cornices, low walls and roofs of the wing).
  Verify: `nix develop --command uv run python -m rebuild section --of both` at z 3, 6, 9 and 11, at y 3, 12, 22, 31, 36 and 45, shows both lines within 2 cm wherever the scan has points from the ground. The report names the largest gap in each.
- [x] 2.5 Check, look at both regions from all nine film cameras in grey and overcast beside the scan, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region nave --without-pictures` and `--region rear_wing` list the entries of 2.4 as ok, every thing of theirs with a median of at most 1 cm or an explained reason. All three rooms are closed, but for holes of windows and doors that are named.

## 3. Right side of the nave (`modeller`)

- [x] 3.1 Trace the whole wall in `outlines/nave-right.toml`: repairs, stains, cracks, scored lines, dark foot and flaked paint (design 1 and 11). Old numbers stay.
  Verify: `nix develop --command uv run python -m rebuild outlines rebuild/church/outlines/nave-right.toml` draws them over the scan. The report counts them, says which are in doubt, and what of the program's 128 proposals was left out and why.
- [x] 3.2 Finish the wall: foot band, stripes, grey strip at the tower, round mouths, small hole, soft tones and marks, with longer, slanting ledges where the red flakes (82, 84 to 88, 90 and 212, the right ones). Add the sample of that flaking.
  Verify: `nix develop --command uv run python -m rebuild view --of rebuild` of the whole wall beside the scan, and `nix develop --command uv run python -m rebuild samples --twice` finds no difference. No mark looks drawn with a pen or like crumpled paper, and no two are alike.
- [x] 3.3 Build the five windows with frames, slabs, spouts and railings, the round window and the two doors with frames, leaves, fans and bars, each in its own condition (91 to 99 and 102, the right ones).
  Verify: `nix develop --command uv run python -m rebuild view` of all five windows and both doors at 200 pixels for each metre beside the scan: the same panes are light, and rust, dents and missing pieces are where the scan has them.
- [x] 3.4 Check, look from *right-side* and *main* overcast and in the late afternoon, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region nave --without-pictures` finds every thing on this wall with a median of at most 1 cm or an explained reason, and `nix develop --command uv run python -m rebuild film --only right-side main` lies beside the scan. The report gives the wall's triangles.

## 4. Left side of the nave (`modeller`)

- [x] 4.1 Trace what the scan shows on this wall into `outlines/nave-left.toml`: the shaded lower third, the blocks' lines, the long crack, the letters, the orange stripes. Then lay out what glare and leaves hide, and mark each such outline as invented.
  Verify: `nix develop --command uv run python -m rebuild outlines rebuild/church/outlines/nave-left.toml` draws them over the scan. The report shows which are seen and which are invented, and that none of the invented ones is a mirrored one of the right side.
- [x] 4.2 Finish the wall, its windows and doors as in 3.2 and 3.3, with the locks and old holes of the left rear door and the bent nail (81, 84 to 89, 91 to 100, 102, 116, 117 and 212, the left ones).
  Verify: `nix develop --command uv run python -m rebuild view` of each at 200 pixels for each metre beside the scan, and the report says for each window what is measured and what glare hides.
- [x] 4.3 Put both sides beside each other, one mirrored. Check, look from *left-side* and *air*, commit and report.
  Verify: `nix develop --command uv run python -m rebuild film --only left-side air` beside the scan, and `nix develop --command uv run python -m rebuild check --region nave --without-pictures` finds every thing on this wall with a median of at most 1 cm or an explained reason.

## 5. Top and back of the nave (`modeller`)

- [x] 5.1 Finish narrow mouldings, cornices, low walls, piers, corner blocks and gutters on both sides (103 to 107, 110), with their dirt and worn edges.
  Verify: `nix develop --command uv run python -m rebuild section --of both` at y 6, 14, 22 and 30 through both edges shows both lines within 2 cm where the scan has points.
- [x] 5.2 Finish the roof: single tiles in tone and slip, the light tiles, the ridge, the mortar at the towers and at the back (108, 109, 111 to 113).
  Verify: `nix develop --command uv run python -m rebuild view --side top` beside the scan shows the light tiles in the same places, and `nix develop --command uv run python -m rebuild film --only belfry air` shows no pattern that repeats.
- [x] 5.3 Finish the back wall with its cover, slatted opening, cracks, the word DRY, dark runs and repairs (83, 114, 115, 118, 203, 213 and 212 there).
  Verify: `nix develop --command uv run python -m rebuild view --side back` of the wall beside the scan, and the word is where the scan has it and of the same size within 2 cm.
- [x] 5.4 Look again at entry 30 and every reason that names the nave (design 6). Check the whole region, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region nave` ends with 0, `--region front` ends with 0 and names no reason as not needed, the nave's room is closed, and the nave has at most 1.4 million triangles.

## 6. Lower part of the rear wing (`modeller`)

- [x] 6.1 Trace the marks of both side walls and the back wall, with the pale patches, both pale bands, the crack, the net of fine cracks and the dark foot (159 to 161, 204, 214), and put them on.
  Verify: `nix develop --command uv run python -m rebuild outlines` for each file draws them over the scan, and `nix develop --command uv run python -m rebuild view` of each wall lies beside it. The report says what was left out and why.
- [x] 6.2 Build the six barred windows with frames, sills and iron bars, each on its own.
  Verify: `nix develop --command uv run python -m rebuild view --points` of each at 600 pixels for each metre beside the church: the same number of bars, within 1 cm of their places.
- [x] 6.3 Build the lower drain pipes with their clamps and ends, and both openings (139, 140).
  Verify: `nix develop --command uv run python -m rebuild view --points` of each pipe beside the church, and the report shows a cut-out of each clamp's foot on its wall.
- [x] 6.4 Check, look from *back-right* and *back-left*, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region rear_wing --without-pictures` lists the entries of this group as ok, with every thing and thin surface of theirs ok or explained.

## 7. Upper part and roofs of the rear wing (`modeller`)

- [x] 7.1 Finish cornices, low walls, piers, corner blocks, gutters and mortar of the low sides, both low roofs with the pipes that cross them, and the slopes of the low back walls.
  Verify: `nix develop --command uv run python -m rebuild section --of both` at y 34, 40 and 46 through both low roofs shows both lines within 2 cm where the scan has points.
- [x] 7.2 Finish the upper walls with their windows, sills, raised strips and pipes, and the upper roof with its ridge.
  Verify: `nix develop --command uv run python -m rebuild view` of both upper walls beside the scan. The report says what is *partly seen* on the right one, and gives its median.
- [x] 7.3 Build the back gable with both scrolls, the round window, the cross and the hook of the cable.
  Verify: `nix develop --command uv run python -m rebuild view --side back` and `view --points` of the cross, from the back and from the side, beside the church.
- [x] 7.4 Check the whole region, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region rear_wing` ends with 0, each new reason in `rebuild/church/reasons.toml` names what in the scan causes it, both rooms are closed, and the wing has at most 600,000 triangles.

## 8. Merge with the towers (`apply`)

- [x] 8.1 Merge `main`, once the towers are in it, and solve the conflicts by design 3: both sides are kept, and the towers' numbers win for the towers. Then give this change's new entries, 260 and up, the numbers that follow the towers' last one, wherever they are named, and take the numbers of the gap before them out of `retired` again. (2026-12-28: `retired` was to be empty. The towers retired 201 in `main`, which their vanes replaced, so it has that number and no other.)
  Verify: `git diff origin/main -- rebuild/church/towers` is empty, every number in `parts.toml` is used once, `retired` has only 201 and no file of the rebuild names a number that the list does not have, and `openspec validate --all --strict` passes.
- [x] 8.2 Run everything that both changed.
  Verify: `nix develop --command uv run python -m rebuild build --twice` finds no difference, `nix develop --command uv run python -m rebuild check --without-pictures` runs through, and `nix develop --command uv run pytest -k rebuild` passes. The report lists each failure of the check with its region; those at the seams are for group 9.
- [x] 8.3 Record 4300 K for the afternoon light, which the user chose on 2026-12-28 when they approved the front with its towers, so that the rounds of group 9 are judged in it. First let the test in `tests/test_rebuild_film.py` ask for it, then change `rebuild/for_blender/pictures.py`. Correct the examples in `rebuild/README.md`, and `arc.md` and `design-look.md`, which still wait for the user's judgement.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py -k cooler` fails before the number changes and passes after it, `grep -rn "3700" rebuild tests` finds no place that calls it the usual light, and `node scripts/check-arc-status.mjs` passes.

## 9. Seams and rounds (`modeller`)

- [x] 9.1 Look at each seam between nave and finished towers, and between roof and gable: walls, cornices, mortar strips, chambers, conductors (design 6). Correct the side of the nave only. (2026-12-28: both conductors pass the nave's cornice now, on the left by 0.7 mm and on the right by 1 mm. Clamp 3 meets the wall on the left. On the right it ends 20 mm before it, and 17 mm before the scan's own wall, so that stays. The dark lump in *belfry* is a slab of cement, the new entry 233.)
  Verify: `nix develop --command uv run python -m rebuild section --of both` at z 3, 8, 10.5 and 12.2 through both towers' nave corners, and close views of each seam from *belfry*, *right-side* and *left-side*: no gap, no overlap that shows.
- [x] 9.2 Draw *main*, *right-side*, *left-side*, *back-right*, *back-left*, *belfry* and *air* overcast and in the late afternoon, look at each in full size and beside the scan, and work in at most six rounds. Keep the pictures of each round in `out/church/rounds/nave/`. (2026-12-28: five rounds, `round-1/` to `round-5/`, and the state before them in `round-0/`.)
  Verify: `nix develop --command uv run python -m rebuild film --only main right-side left-side back-right back-left belfry air` after each round. The report has a table with the rounds: the three worst faults, what was changed, and what is left.
- [x] 9.3 Look at the church as one building: the same red on all sides, the same white and the same wear and sharpness as front and towers. Say in one sentence for each of the nine pictures whether it would be taken for a photo at first sight, and if not, what prevents it. List what is invented, in doubt and decided. Commit and report. (2026-12-28: the check ended with 0 and left nothing open, the second build showed no difference, the nave has 1,185,256 triangles and the wing 594,178.)
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0, `build --twice` finds no difference, both budgets hold, and `git status --short` is empty.

## 10. Limits, faults, whole-change check (`apply`)

- [x] 10.1 Run the full check, and write down its time, its peak memory, the time of one build and of one film picture. Compare them with design 9. The user cut the testing on 2026-12-28: the reasons and sections of the groups before are not gone through again.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0 within 15 minutes and 10 GB. One build is measured three times; its limit of 90 s is an open point if it does not hold, and is not raised. The report has the table with median and share for each region and the ten worst things.
- [x] 10.2 Build in the five faults of design 12, one after the other, check, and take each out again.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` with the region of the fault ends with 1 for each of the five and names the right entry, thing or room. Quote the values, and those of the region beside them. Afterwards `git diff` shows nothing of the faults.
- [x] 10.3 Decide whether a limit changes, by the rule of design 12, and write a dated entry with the values into `design-blueprint-and-checks.md`. If one changes: first a test with its new border, then the code, then the delta of `rebuild-checks` in this change.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_thin.py` and `openspec validate rebuild-nave --strict` pass, and the entry quotes the values of 10.1 and 10.2.
- [x] 10.4 Let the test of the real church in `tests/test_rebuild_church.py` ask for both regions as well: every entry with as many things as places, a material for every part, at most 1.4 million and 600,000 triangles, and at most 3.2 million for the whole church.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_assembly.py` passes. The test fails while one drain pipe is left out, and while the limit of the nave is 1,000.
- [x] 10.5 Write what `modeller` decided into `docs/arcs/closed/2026-12-29-agent-rebuild/`, in a document named by its day and `-nave.md`, like that of the front: invented, in doubt, decided, for both regions.
  Verify: every entry of both regions that `parts.toml` calls *invented* or *partly seen* is in it, and `node scripts/check-arc-status.mjs` passes.
- [x] 10.6 Make the review page with `--since`, from the list that the user approved last. It is not published.
  Verify: `git show dfee269:rebuild/church/parts.toml > out/parts-before.toml` and `nix develop --command uv run python -m rebuild page --since out/parts-before.toml` write it, and its step `Changes` has a card for each new or corrected entry. Look at it at the width of a phone: no picture is empty, cut off or older than the church.
- [x] 10.7 Go through every scenario of this change's specs. The user cut the testing on 2026-12-28: the report names only what no test covers.
  Verify: each line that `grep -rn "#### Scenario" openspec/changes/rebuild-nave/specs` prints has a test, or is named in the report.
- [x] 10.8 Run `ruff`, `pyright` and the tests of the files that this group touched. The user cut the testing on 2026-12-28: the full gates run once, in the pre-push hook, and the CI variant on GitHub.
  Verify: all of them pass, and `git diff --stat origin/main -- src pyproject.toml uv.lock` prints nothing.

## Workflow follow-up

- The parent gives each agent the lock for heavy commands, and tells the owner of the other change when a shared file has to change.
- If the towers have not landed when group 7 is done, the parent decides whether 9.2 starts first. Group 8 comes before group 10 in any case.
- Before the worktree is returned, the parent copies `film/`, `rounds/`, `outlines/`, `samples/`, `pictures/`, `page/`, `church.blend`, `church.json`, `church.npz` and `checks.json` of the output folder to `out/church/` of the main checkout.
- The parent merges without asking once all checks on GitHub are green, as `arc.md` says.
- The archive step notes in `docs/arcs/closed/2026-12-29-agent-rebuild/arc.md` that nave and rear wing are built.
