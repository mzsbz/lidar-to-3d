# Tasks

Baseline: the branch starts at `2e44bc4`, with front and towers. There are no known failures. Task 4.2 writes down the baseline after the merge of `rebuild-nave`, and everything after it is compared with that one.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The output folder" is `out/church/` of the worktree. It holds the blueprint; if that is missing, stop and say so. Trials and pictures of planning are in `out/church/plan-surroundings/`; their code is a start to read and not to copy. The scan and the main checkout with its `out/` are read only.

**Heavy commands** (`check`, `film`, `samples`, `build`, `page`, `heights`, tests with Blender, the gates) run one at a time on this computer, with the lock that the parent names. Never hold it while thinking.

**Owners:** groups 1, 4 and 8 are for `apply`, groups 2, 3, 5, 6 and 7 for `modeller`, one group and one agent at a time. An owner stops at the end of its group, commits and reports. After each group of `modeller` the parent session looks at the pictures, hands weak work back or gives out the next group.

**Groups 1 to 3 do not wait for the merge of `rebuild-nave`** and can start at once. They change nothing in `parts.toml`, `volumes.py`, `assembly.py`, `checks.py`, `building.toml` or the arc's documents. Group 4 starts after the merge.

**Nobody asks the user anything** (design 1). Decide by the scan and the agreed design, and write the decision and its reason into the report. If another region would have to change, report it to the parent and leave it.

**From group 5 on, every group of `modeller` ends the same way:** `nix develop --command uv run python -m rebuild build --twice` finds no difference, and `ruff`, `pyright` and the tests of the files it touched are clean. The report shows the pictures of the film cameras that see the group's work, in both lights, beside the scan from the same camera. It gives triangles without copies and with them, the seconds of the region, and what is invented, in doubt and decided. It says for each row of design 11 and of the front's design 13 what was found.

**While the surroundings are unfinished** `check` ends with 1, because entries are missing.

**What CI cannot prove:** it has no Blender, no scan and no GPU. It sees the tools, the growing of trees and that the scripts can be read. The other proofs exist only on this machine, and the pull request says so.

## 1. Heights and growth (`apply`, does not wait for the merge)

- [ ] 1.1 Write tests for the table of heights, one for each scenario of `rebuild-blueprint` and one for the corner outside the scan of `rebuild-surroundings`, in `tests/test_rebuild_points.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_points.py -k heights` fails.
- [ ] 1.2 Write `rebuild heights` (design 6), one cube of points in memory at a time, with the measures of design 2 against spikes and mounds. Given the lines of an edge, it also says how much ground inside has few or no points and which corner lies outside.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_points.py -k heights` passes, and `nix develop --command uv run python -m rebuild heights` with the edge of design 2 names a median of at most 4.5 mm for the forecourt and shares within one hundredth of the table in design 2.
- [ ] 1.3 Write tests for growing, one for each scenario of *A plant grows from its numbers*, and one that a seed gives the same tree, in the new file `tests/test_rebuild_trees.py`. They need no Blender.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_trees.py` fails.
- [ ] 1.4 Write the growth in `rebuild/church/surroundings/` without `bpy` (design 5). Commit and report that group 2 is for `modeller`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_trees.py` passes, `nix develop --command pyright` and `nix develop --command ruff check src rebuild tests` are clean, and `git status --short` is empty.

## 2. Trees by themselves (`modeller`, does not wait for the merge)

- [ ] 2.1 Write wood, twigs, leaves and bark for Blender beside the growth. Grow the back left tree, the right middle tree and the shrubs on the right with the foot, fork, thickness and crown that the scan shows (design 3 and 5). Draw them with a throwaway script in the output folder, beside a copy of the last church file.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_trees.py` passes with the recorded numbers of all three, and the report shows each beside `nix develop --command uv run python -m rebuild view --side right --points` of its box, with trunk, fork and outline of the crown within 30 cm.
- [ ] 2.2 Look at them from near and far in both lights and repair what design 5 names: root, bends of the trunk, one shape and one green of the leaves, dead twigs, the ball of a crown on a pole. Three rounds at most. Commit and report whether near and far picture would be taken for a photo, and if not, why. Group 6 starts only after the parent has said yes.
  Verify: the report has the views of *right-side*, *back-right* and *back-left* and one near view of each trunk and crown in both lights, the wood has at most 50,000 triangles together, and `git status --short` is empty.

## 3. Paving and its outlines (`modeller`, does not wait for the merge)

- [ ] 3.1 Write tests, marked `blender`, for the paving, one for each scenario of `rebuild-kit`, in the new file `tests/test_rebuild_paving.py`, and add the material's name to the vocabulary.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_paving.py tests/test_vocabularies.py` fails.
- [ ] 3.2 Make the paving in `rebuild/church/kit/ground.py`, with a sample that copies a flower shape and a piece of plain paving of the forecourt.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_paving.py tests/test_vocabularies.py` passes, `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and the sample lies beside the scan in the report, at 300 pixels for each metre.
- [ ] 3.3 Trace from above in `rebuild/church/outlines/ground.toml`: all seven flower shapes, each on its own, the borders, patches, earth, missing stones, dark joints, stains, the joints and cracks of paths and ramp. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild outlines rebuild/church/outlines/ground.toml` draws them over the scan. The report counts them, says which are in doubt, and what was left out because a car, a shadow or leaves made it.

## 4. Merge, tools, the user's decision (`apply`)

- [ ] 4.1 Once `rebuild-nave` has landed, merge `main` into the branch. If it has not landed, stop and report. Look whether the plan still fits: names of functions, entries that wait for the ground, numbers of cameras.
  Verify: `git merge-base --is-ancestor origin/main HEAD` exits 0, `ls openspec/changes/archive/*-rebuild-nave/tasks.md` finds the file, and `openspec validate rebuild-surroundings --strict` passes.
- [ ] 4.2 Write down the baseline: seconds of a build, triangles of the church, time and peak memory of the full check, its reasons that name the ground, the size of `church.blend`, and the last run of the gates. Write `out/parts-before.toml` from the list that the user approved last.
  Verify: `nix develop --command uv run python -m rebuild build --twice` finds no difference, `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0, and `git show dfee269:rebuild/church/parts.toml | cmp - out/parts-before.toml` prints nothing.
- [ ] 4.3 Write the user's decision of 2026-12-28 (design 1, with its words, and design 2 to 4 in short) into the arc: a dated entry under `Amendments` and the row *Surroundings* in `map.md`, the settled points in `arc.md`, and in `design-look.md` the open point about ground beyond the scan and the horizon.
  Verify: `grep -n "scan ends" docs/arcs/open/agent-rebuild/map.md docs/arcs/open/agent-rebuild/arc.md docs/arcs/open/agent-rebuild/design-look.md` finds all three, and `node scripts/check-arc-status.mjs` passes.
- [ ] 4.4 Write tests for copies, one for each scenario of `rebuild-assembly`, in `tests/test_rebuild_assembly.py` and `tests/test_rebuild_checks.py`, and that a region gets a table of heights by name and a damaged one stops the build.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py tests/test_rebuild_checks.py -k "copies or heights"` fails.
- [ ] 4.5 Build `site.add_copies` (design 7) and hand tables of heights to regions. Let `build` print triangles without copies and with them, and the seconds of each region.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py tests/test_rebuild_checks.py -k "copies or heights"` passes, and all arrays and parts of the church from 4.2 are unchanged but for the new, empty ones.
- [ ] 4.6 Write tests for reasons with an end, one for each scenario of `rebuild-checks`, in `tests/test_rebuild_checks.py`, `tests/test_rebuild_parts.py` and `tests/test_rebuild_page.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_parts.py tests/test_rebuild_page.py -k reaches` fails.
- [ ] 4.7 Let a reason for a distance say how far it reaches, and show it in the report, the summary and the page (design 6).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_parts.py tests/test_rebuild_page.py -k reaches` passes, and `nix develop --command uv run python -m rebuild check --region front --without-pictures` ends with 0 as before.
- [ ] 4.8 Write tests for the floor of film pictures, marked `blender`, with the small house on a piece of ground, one for each scenario of `rebuild-film` but the one of the church, in `tests/test_rebuild_film.py`. Add one that film pictures without a recorded floor equal those of before.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py -k floor` fails.
- [ ] 4.9 Build the floor (design 4): recorded in `building.toml` with the entry below whose lower edge it begins, its colour, what it throws back and where it fades. It levels out within 10 m of the edge.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py tests/test_rebuild_drawings.py` passes, the older tests unchanged.
- [ ] 4.10 Describe copies, reasons with an end, `heights` and the floor in `rebuild/README.md`, and the first three with their numbers in a dated entry of `design-blueprint-and-checks.md`. Run what was touched, commit, and report that group 5 is for `modeller`.
  Verify: `grep -n "add_copies\|reaches\|heights\|floor" rebuild/README.md` finds each of the four, `nix develop --command uv run pytest -k rebuild` passes, `nix develop --command pyright` and `nix develop --command ruff check src rebuild tests` are clean, and `git status --short` is empty.

## 5. List, ground, edge, seams (`modeller`)

- [ ] 5.1 Go over the region in close views and compare with entries 162 to 209. Correct the notes of 162, 165 to 169: set stones, not asphalt. Make what design 3 names *leave out*, with the user's decision and the evidence in the note, and add the cut-off finds and the side of the edge as new entries with the next free numbers. Settle the two thin things beside the right middle tree.
  Verify: the report has the table of design 3 with what was found again and every new find with a picture, `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_parts.py` passes, and `git diff origin/main -- rebuild/church/parts.toml` changes neither `reviewed` nor an old number.
- [ ] 5.2 Record the edge, write the table of heights, look at it for steps where cars, people and trunks stood, and measure all seams of design 8 again on the finished church.
  Verify: `nix develop --command uv run python -m rebuild heights` prints medians no more than 1 mm above those of the design and names no corner outside. The report has these, a map of the places without points, and the seams with old and new heights.
- [ ] 5.3 Write tests in `tests/test_rebuild_church.py`: the seams along the foot of the church every 10 cm and at all four side doors; the edge with both numbers of its scenario; nothing outside of it but leaves. Remove `test_the_empty_regions_of_the_church` (design 10).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k "seam or edge"` fails, on both rear doors with the rough ground.
- [ ] 5.4 Correct the surroundings in `volumes.py`, and build ground, edge, side and the large bodies, still in plain materials: both raised paths with the groove, the low step, the ramp, both stairs, the concrete square, the round kerb and the kerb of the bank (162, 163, 165, 166, 172 to 176, 178, 180 to 185, 187, 188).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k "seam or edge"` passes, and `nix develop --command uv run python -m rebuild section --of both` at y -5, 8.5, 27, 36, 50 and x -14, 0, 14 shows both lines within 2 cm wherever paving or path has points. The report names the largest gap in each.
- [ ] 5.5 Give the right lawn, the bank and the path above it their reasons with an end (design 6), and measure reason 136 and every other one that names the ground again. Look at the edge, below walls and at the side doors for gaps and spikes. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` finds each thing of 5.4 with a median of at most 1 cm or within its reason, no other region worse than in 4.2, and no reason that is not needed. `nix develop --command uv run python -m rebuild film --only main door right-side left-side back-right back-left` lies beside the scan in the report.

## 6. Surfaces, railings, plants (`modeller`)

- [ ] 6.1 Put paving, earth and concrete on, and finish borders, round mouths, groove, stairs and path surfaces (162 to 169, 172 to 176, 178, 180, 183 to 185, 187, 188).
  Verify: `nix develop --command uv run python -m rebuild view --side top --of rebuild` of the forecourt, both sides and the back beside the scan: flowers and borders lie within 3 cm, and no pattern repeats.
- [ ] 6.2 Build the white railings of the ramp and the blue handrails of the stairs, with their feet (177, 186).
  Verify: `nix develop --command uv run python -m rebuild view --points` of each railing at 600 pixels for each metre beside the church, and the report says what of the handrails is invented.
- [ ] 6.3 Hand over both trees and the shrubs of group 2 with copies (189, 190), finish lawns and bank with their tufts (181, 182), and plant the weeds (164).
  Verify: `nix develop --command uv run python -m rebuild check --region surroundings --without-pictures` ends with 0, with 2 trees and 1 group of shrubs at their places. In `nix develop --command uv run python -m rebuild view --side top --of rebuild` of both lawns bare earth lies where the scan has it.
- [ ] 6.4 Look at the trees against the light, and at the contact of trunks, tufts, stairs and railings with the ground. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild film` draws all nine cameras in both lights, they are in the report beside the scan, and the region has at most 430,000 triangles without copies.

## 7. Rounds (`modeller`)

- [ ] 7.1 Look at all nine pictures in full size, in both lights and beside the scan, and work in at most four rounds. Keep the pictures of each round in `out/church/rounds/surroundings/`.
  Verify: `nix develop --command uv run python -m rebuild film` after each round. The report has a table with the rounds: the three worst faults, what was changed, and what is left.
- [ ] 7.2 Measure the four places of design 4 again. Write them for step 7 into a dated entry of `design-look.md`, with the paving, the floor and what is said there about *back-right* and *back-left*. Say in one sentence for each of the nine pictures whether it would be taken for a photo of a finished model, and if not, what prevents it. Commit and report.
  Verify: the chamber lies within 5 of 255 of the approved picture, `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0, `git diff origin/main --stat -- rebuild/church/towers rebuild/church/front rebuild/church/nave rebuild/church/rear_wing` prints nothing but what the parent agreed to, and `git status --short` is empty.

## 8. Limits, faults, whole-change check (`apply`)

- [ ] 8.1 Run the full check, and write down its time, its peak memory, the seconds of each region, the size of the church file, and the time of one film picture with and without the graphics card. Compare them with design 9, and look at every failure and reason of the surroundings.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0 within 15 minutes and 10 GB, `check` then draws the pictures, the church builds in at most 90 s and the surroundings in at most 20 s more, one film picture takes at most 30 s and with `CUDA_VISIBLE_DEVICES=-1` at most 5 min.
- [ ] 8.2 Build in the six faults of design 10, one after the other, look for each, and take each out again. Decide by the rule there whether a limit changes, and write a dated entry with the values into `design-blueprint-and-checks.md`. If one changes: first a test with its new border, then the code, then the delta in this change.
  Verify: `check`, `build --twice`, `heights` or `nix develop --command uv run pytest tests/test_rebuild_church.py` fails for each of the six and names the right entry, door, corner or part; the entry quotes the values. Afterwards `git diff --stat -- rebuild` is empty.
- [ ] 8.3 Let the test of the real church in `tests/test_rebuild_church.py` ask for the surroundings as well: every entry with as many things as places, a material for every part, at most 450,000 triangles without copies, 10,000 in templates and 60,000 copies. The church keeps its 3.2 million without the surroundings.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_assembly.py` passes. The test fails while one flower shape is left out, and while the limit for the surroundings is 1,000.
- [ ] 8.4 Write what `modeller` decided into `docs/arcs/open/agent-rebuild/`, in a document named by its day and `-surroundings.md`, like that of the front: invented, in doubt, decided, left out, and filled in from beside.
  Verify: every entry of the surroundings that `parts.toml` calls *invented*, *partly seen* or newly *leave out* is in it, and `node scripts/check-arc-status.mjs` passes.
- [ ] 8.5 Make the review page with `--since`. It is not published.
  Verify: `nix develop --command uv run python -m rebuild page --since out/parts-before.toml` writes it, and its step `Changes` has a card for the paving and for each new, corrected or removed entry. Look at it at the width of a phone: no picture is empty, cut off or older than the church.
- [ ] 8.6 Go through every scenario of this change's specs and name the test that asserts it. Say in the report which requirements only this machine has proven.
  Verify: the report lists each line that `grep -rn "#### Scenario" openspec/changes/rebuild-surroundings/specs` prints, with its test.
- [ ] 8.7 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped, `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, and `git diff --stat origin/main -- src pyproject.toml uv.lock` prints nothing.

## Workflow follow-up

- The parent may start groups 1 to 3 at once, and group 4 only after `rebuild-nave` has landed. It gives each agent the lock for heavy commands.
- After group 2 the parent looks at the trees near and far and decides whether group 6 may use them.
- Before the worktree is returned, the parent copies `film/`, `rounds/`, `outlines/`, `samples/`, `pictures/`, `page/`, `church.blend`, `church.json`, `church.npz` and `checks.json` of the output folder to `out/church/` of the main checkout.
- The parent merges without asking once all checks on GitHub are green, as `arc.md` says.
- The archive step notes in `docs/arcs/open/agent-rebuild/arc.md` that the surroundings are built, and that the user judges the finished church next.
