# Tasks

Baseline: the branch starts at `2e44bc4`, with front and towers. There are no known failures. Task 3.2 writes down the baseline after the merge of `rebuild-nave`, and everything after it is compared with that one.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The output folder" is `out/church/` of the worktree. It holds the blueprint; if that is missing, stop and say so. Trials and pictures of planning are in `out/church/plan-surroundings/`; their code is a start to read and not to copy. The scan and the main checkout with its `out/` are read only.

**Heavy commands** (`check`, `film`, `samples`, `build`, `page`, `heights`, tests with Blender, the gates) run one at a time on this computer, with the lock that the parent names. Never hold it while thinking.

**Owners:** groups 1, 3 and 7 are for `apply`, groups 2, 4, 5 and 6 for `modeller`, one group and one agent at a time. An owner stops at the end of its group, commits and reports. After each group of `modeller` the parent session looks at the pictures, hands weak work back or gives out the next group.

**Groups 1 and 2 do not wait for the merge of `rebuild-nave`** and can start at once. They change nothing in `parts.toml`, `volumes.py`, `assembly.py`, `checks.py`, `building.toml` or the arc's documents. Group 3 starts after the merge.

**The user cut the testing on 2026-12-28:** "i think we're being overzealous with the testing". So the whole church is checked once, at the end of group 6, and `build --twice` runs once, just before it. During the work only `ruff`, `pyright` and the tests of touched files run. The pre-push hook runs the gates once, and GitHub runs the CI variant. New behaviour gets one test for each behaviour, not for each value.

**Nobody asks the user anything** (design 1). Decide by the scan and the agreed design, and write the decision and its reason into the report. If another region would have to change, report it to the parent and leave it.

**Groups 4 and 5 end the same way:** `check --region surroundings --without-pictures` runs once, when the group is finished, and `ruff`, `pyright` and the tests of the files it touched are clean. The report shows the pictures of the film cameras that see the group's work, in both lights, beside the scan from the same camera. It gives the triangles, those of the grass apart, the seconds of the region, and what is invented, in doubt and decided. It says for each row of design 10 and of the front's design 13 what was found.

**While the surroundings are unfinished** their check ends with 1, because entries are missing.

**What CI cannot prove:** it has no Blender, no scan and no GPU. It sees the tools and that the scripts can be read. The other proofs exist only on this machine, and the pull request says so.

## 1. Heights (`apply`, does not wait for the merge)

- [x] 1.1 Write tests for the table of heights, one for each scenario of `rebuild-blueprint` and one for the corner outside the scan of `rebuild-surroundings`, in `tests/test_rebuild_points.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_points.py -k heights` fails.
- [x] 1.2 Write `rebuild heights` (design 5), one cube of points in memory at a time, with the measures of design 2 against spikes and mounds. Given the lines of an edge, it also says how much ground inside has few or no points and which corner lies outside.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_points.py -k heights` passes, and `nix develop --command uv run python -m rebuild heights` with the edge of design 2 names a median of at most 4.5 mm for the forecourt and shares within one hundredth of the table in design 2.

## 2. Paving and its outlines (`modeller`, does not wait for the merge)

- [x] 2.1 Write tests, marked `blender`, for the paving, one for each scenario of `rebuild-kit`, in the new file `tests/test_rebuild_paving.py`, and add the material's name to the vocabulary.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_paving.py tests/test_vocabularies.py` fails.
- [x] 2.2 Make the paving in `rebuild/church/kit/ground.py`, with a sample that copies a flower shape and a piece of plain paving of the forecourt.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_paving.py tests/test_vocabularies.py` passes, `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and the sample lies beside the scan in the report, at 300 pixels for each metre.
- [x] 2.3 Trace from above in `rebuild/church/outlines/ground.toml`: all seven flower shapes, each on its own, the borders, patches, earth, missing stones, dark joints, stains, the joints and cracks of paths and ramp. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild outlines rebuild/church/outlines/ground.toml` draws them over the scan. The report counts them, says which are in doubt, and what was left out because a car, a shadow or leaves made it.

## 3. Merge, tools, the user's decision (`apply`)

- [x] 3.1 Once `rebuild-nave` has landed, merge `main` into the branch. If it has not landed, stop and report. Look whether the plan still fits: names of functions, entries that wait for the ground, numbers of cameras.
  Verify: `git merge-base --is-ancestor origin/main HEAD` exits 0, `ls openspec/changes/archive/*-rebuild-nave/tasks.md` finds the file, and `openspec validate rebuild-surroundings --strict` passes.
- [x] 3.2 Write down the baseline from the records of `rebuild-nave`, without running anything again: seconds of a build, triangles of the church, distances of each region, time and peak memory of the full check, and the last run of the gates. List the reasons that name the ground. Write `out/parts-before.toml` from the list that the user approved last.
  Verify: the report names the source of each number, and `git show dfee269:rebuild/church/parts.toml | cmp - out/parts-before.toml` prints nothing.
- [x] 3.3 Write both decisions of the user and those of the parent of 2026-12-28 (design 1, with the words, and design 2 to 4 in short) into the arc: a dated entry under `Amendments` in `map.md`; every place in `map.md` and `arc.md` that still promises new trees; and in `design-look.md` the leaves and bark of new trees and the open point about ground beyond the scan and the horizon.
  Verify: `grep -n "scan ends" docs/architecture/church-rebuild.md docs/arcs/closed/2026-12-29-agent-rebuild/arc.md docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md` finds all three, `grep -n -i "tree" docs/architecture/church-rebuild.md docs/arcs/closed/2026-12-29-agent-rebuild/arc.md docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md` shows no line that still promises one, and `node scripts/check-arc-status.mjs` passes.
- [x] 3.4 Write tests in `tests/test_rebuild_assembly.py`: a region gets a table of heights by name, a damaged one stops the build, and `build` prints the seconds of each region.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py -k "heights or seconds"` fails.
- [x] 3.5 Hand tables of heights to regions like outlines (design 5), and let `build` print the seconds of each region.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py -k "heights or seconds"` passes, and so do the older tests in that file, unchanged.
- [x] 3.6 Write tests for reasons with an end, with made-up surfaces and without Blender: one below and above the end, one for a number that excuses nothing, and one for the page, in `tests/test_rebuild_checks.py`, `tests/test_rebuild_parts.py` and `tests/test_rebuild_page.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_parts.py tests/test_rebuild_page.py -k reaches` fails.
- [x] 3.7 Let a reason for a distance say how far it reaches, and show it in the report, the summary and the page (design 5).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_parts.py tests/test_rebuild_page.py` passes, the older tests unchanged.
- [x] 3.8 Write tests for the floor of film pictures, marked `blender`, with the small house on a piece of ground, in `tests/test_rebuild_film.py`: one for the horizon, and one that the floor is only in film pictures. The older tests cover a building without a floor, and task 6.2 measures the light on the church.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py -k floor` fails.
- [x] 3.9 Build the floor (design 4): recorded in `building.toml` with the entry below whose lower edge it begins, its colour, what it throws back and where it fades. It levels out within 10 m of the edge.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py tests/test_rebuild_drawings.py` passes, the older tests unchanged.
- [x] 3.10 Describe reasons with an end, `heights` and the floor in `rebuild/README.md`, and the first two with their numbers in a dated entry of `design-blueprint-and-checks.md`. Run what was touched, commit, and report that group 4 is for `modeller`.
  Verify: `grep -n "reaches\|heights\|floor" rebuild/README.md` finds each of the three, the tests of the files that this group touched pass, `nix develop --command pyright` and `nix develop --command ruff check src rebuild tests` are clean, and `git status --short` is empty.

## 4. List, ground, edge, seams (`modeller`)

- [x] 4.1 Go over the region in close views and compare with entries 162 to 209. Correct the notes of 162, 165 to 169: set stones, not asphalt. Make what design 3 names *leave out*, with who decided it and why in the note, and with places that hold nothing that is built. Raise the lower side of the box of 207 around the right shrubs (x 14 to 18.7, y 25.7 to 29.6) above the ground, and look whether another box of it reaches into the ground. Add the cut-off finds as new entries with the next free numbers. The sides of the edge are entry 234 since group 3, because the floor needs the number: five places with heights from the trial, to be corrected. Settle the two thin things at (13.0, 28.9) and (14.6, 24.8).
  Verify: the report has the table of design 3 with what was found again and every new find with a picture, `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_parts.py` passes, and `git diff origin/main -- rebuild/church/parts.toml` changes neither `reviewed` nor an old number. `nix develop --command uv run python -m rebuild heights` with the edge of design 2 has heights below the right shrubs wherever the scan has ground points, and no fewer than before on both lawns and beside the ramp.
- [x] 4.2 Record the edge, write the table of heights, look at it for steps where cars, people and trunks stood, and measure all seams of design 7 again on the finished church.
  Verify: `nix develop --command uv run python -m rebuild heights --without 172 174 175 176` ends with 0 and names no corner outside, with medians of at most 3 mm for entry 162 and 5 mm for both places of 165 (measured: 1.9, 3.6 and 2.8). With `--box 13.2 -1 -0.5 16 20 1.6` and `--box -11.95 6 0.8 -11 32 2` the medians are at most 5 mm (measured: 4.0 and 3.6). The report has these, a map of the places without points, and the seams with old and new heights.
- [x] 4.3 Write tests in `tests/test_rebuild_church.py`: the seams along the foot of the church every 10 cm and at all four side doors; the edge with both numbers of its scenario; nothing outside of it. Remove `test_the_empty_regions_of_the_church` (design 9).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k "seam or edge"` fails, on both rear doors with the rough ground.
- [x] 4.4 Correct the surroundings in `volumes.py`, and build ground, edge, side and the large bodies, still in plain materials: both raised paths with the groove, the low step, the ramp, both stairs, the concrete square, the round kerb with its earth and the kerb of the bank (162, 163, 165, 166, 172 to 176, 178, 180 to 185, 187, 188).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k "seam or edge"` passes, and `nix develop --command uv run python -m rebuild section --of both` at y -5, 8.5, 27, 36, 50 and x -14, 0, 14 shows both lines within 2 cm wherever paving or path has points. The report names the largest gap in each.
- [x] 4.5 Give the right lawn, the bank and the path above it their reasons with an end (design 5), and add them to `reasons.toml`. The reasons of other regions that name the ground, such as 136, wait for the full check in 6.2. Look at the edge, below walls and at the side doors for gaps and spikes. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region surroundings --without-pictures`, run once, finds each thing of 4.4 with a median of at most 1 cm or within its reason. `nix develop --command uv run python -m rebuild film --only main door right-side left-side back-right back-left` lies beside the scan in the report.

## 5. Surfaces, railings, grass (`modeller`)

- [x] 5.1 Put paving, earth and concrete on, and finish borders, round mouths, groove, stairs and path surfaces (162 to 169, 172 to 176, 178, 180, 183 to 185, 187, 188).
  Verify: `nix develop --command uv run python -m rebuild view --side top --of rebuild` of the forecourt, both sides and the back beside the scan: flowers and borders lie within 3 cm, and no pattern repeats.
- [x] 5.2 Build the white railings of the ramp and the blue handrails of the stairs, with their feet (177, 186).
  Verify: `nix develop --command uv run python -m rebuild view --points` of each railing at 600 pixels for each metre beside the church, and the report says what of the handrails is invented.
- [x] 5.3 Write two tests for the grass of design 6: in `tests/test_rebuild_church.py`, marked `blender`, that all blades are *invented*, at most 6 cm above the soil and inside the edge; and in `tests/test_rebuild_checks.py`, with a small made-up lawn and without Blender, that blades do not hide a lawn 10 cm too low.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_checks.py -k grass` fails for the church. The second one may pass at once, because `rebuild-nave` built what it needs.
- [x] 5.4 Finish lawns and bank with their blades (181, 182), and plant the weeds (164).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_checks.py -k grass` passes, and in `nix develop --command uv run python -m rebuild view --side top --of rebuild` of both lawns bare earth lies where the scan has it.
- [x] 5.5 Look at the grass from the nearest cameras, and at the contact of tufts, stairs and railings with the ground. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild film` draws all nine cameras in both lights, they are in the report beside the scan, the region has at most 770,000 triangles, and `nix develop --command uv run python -m rebuild check --region surroundings --without-pictures`, run once, ends with 0.

## 6. Rounds and the one full check (`modeller`)

- [x] 6.1 Look at all nine pictures of 5.5 in full size, in both lights and beside the scan, and work in at most two rounds. Each draws only the cameras that a correction touches. Keep the pictures of each round in `out/church/rounds/surroundings/`.
  Verify: `nix develop --command uv run python -m rebuild film --only` with these cameras after each round. The report has a table with the rounds: the three worst faults, what was changed, and what is left.
- [x] 6.2 Measure the four places of design 4 again. Write them for step 7 into a dated entry of `design-look.md`, with the paving, the floor and what is said there about *back-right* and *back-left*. Say in one sentence for each of the nine pictures whether it would be taken for a photo of a finished model, and if not, what prevents it. Then build twice and run the one full check of this change, with its pictures. Measure the reasons that name the ground in it, and remove those that nothing needs any more. If something fails, repair it and check only its region again. Commit and report the seconds of each region, the time and peak memory of the check, and the size of the church file beside design 8. A check of more than 900 s is reported openly for #67 and not worked on.
  Verify: the chamber lies within 5 of 255 of the approved picture, `nix develop --command uv run python -m rebuild build --twice` finds no difference, `nix develop --command uv run python -m rebuild check` ends with 0, no other region is worse than in 3.2, `git diff origin/main --stat -- rebuild/church/towers rebuild/church/front rebuild/church/nave rebuild/church/rear_wing` prints nothing but what the parent agreed to, and `git status --short` is empty.

## 7. Limits, documents (`apply`)

- [x] 7.1 Let the test of the real church in `tests/test_rebuild_church.py` ask for the surroundings as well: every entry with as many things as places, a material for every part, at most 800,000 triangles. The church keeps its 3.2 million without the surroundings.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_assembly.py` passes.
- [x] 7.2 Write what `modeller` decided into `docs/arcs/closed/2026-12-29-agent-rebuild/`, in a document named by its day and `-surroundings.md`, like that of the front: invented, in doubt, decided, left out, and filled in from beside. Write the measured values of 6.2 beside the limits of design 8 into a dated entry of `design-blueprint-and-checks.md`.
  Verify: every entry of the surroundings that `parts.toml` calls *invented*, *partly seen* or newly *leave out* is in it, and `node scripts/check-arc-status.mjs` passes.
- [x] 7.3 Make the review page with `--since`, compared with the list of `main` (83c8572), because compared with the list that the user approved last it would have 295 files and 256 is the most. It is not published.
  Verify: `git show 83c8572:rebuild/church/parts.toml > out/parts-before-surroundings.toml` and `nix develop --command uv run python -m rebuild page --since out/parts-before-surroundings.toml` write it, and its step `Changes` has a card for the paving and for each new, corrected or removed entry. Look at it at the width of a phone: no picture is empty, cut off or older than the church.
- [x] 7.4 Commit everything, and name in the report only the requirements that no test covers. The pre-push hook then runs the full gates once, and GitHub the CI variant; nobody runs them by hand.
  Verify: the tests of the files that this group touched pass, `nix develop --command pyright` and `nix develop --command ruff check src rebuild tests` are clean, `git diff --stat origin/main -- src pyproject.toml uv.lock` prints nothing, and `git status --short` is empty.

## Workflow follow-up

- Group 1 is done. The parent may start group 2 at once, and group 3 only after `rebuild-nave` has landed. It gives each agent the lock for heavy commands.
- Before the worktree is returned, the parent copies `film/`, `rounds/`, `outlines/`, `samples/`, `pictures/`, `page/`, `church.blend`, `church.json`, `church.npz` and `checks.json` of the output folder to `out/church/` of the main checkout.
- The parent merges without asking once all checks on GitHub are green, as `arc.md` says.
- The archive step notes in `docs/arcs/closed/2026-12-29-agent-rebuild/arc.md` that the surroundings are built, and that the user judges the finished church next.
