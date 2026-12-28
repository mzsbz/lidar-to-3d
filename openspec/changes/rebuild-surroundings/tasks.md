# Tasks

Baseline: the branch starts at `2e44bc4`, with front and towers. There are no known failures. Task 1.2 writes down the baseline after the merge of `rebuild-nave`, and everything below is compared with that one.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The gates" are `sh scripts/project.sh gates`. "The output folder" is `out/church/` of the worktree. It holds the blueprint; if that is missing, stop and say so. Trials and pictures of planning are in `out/church/plan-surroundings/`; their code is a start to read and not to copy. The scan and the main checkout with its `out/` are read only.

**Heavy commands** (`check`, `film`, `samples`, `build`, `page`, `heights`, tests with Blender, the gates) run one at a time on this computer, with the lock that the parent names. Never hold it while thinking.

**Owners:** groups 1 and 8 are for `apply`, groups 2 to 7 for `modeller`, one group and one agent at a time. An owner stops at the end of its group, commits and reports. After each group of `modeller` the parent session looks at the pictures, hands weak work back or gives out the next group.

**Nobody asks the user anything** (design 1). Decide by the scan and the agreed design, and write the decision and its reason into the report. If another region would have to change, report it to the parent and leave it.

**Every group of `modeller` ends the same way:** `nix develop --command uv run python -m rebuild build --twice` finds no difference, and `ruff`, `pyright` and the tests of the files it touched are clean. The report shows the pictures of the film cameras that see the group's work, in both lights, beside the scan from the same camera. It gives triangles without copies, in templates and with copies, the seconds of the region, and what is invented, in doubt and decided. It says for each row of design 15 and of the front's design 13 what was found.

**While the surroundings are unfinished** `check` ends with 1, because entries are missing. The Verify of groups 2 to 6 says which lines have to be right.

**What CI cannot prove:** it has no Blender, no scan and no GPU. It sees the tools, the growing of trees and that the scripts can be read, and nothing of how the surroundings look or how near they are to the scan. These proofs exist only on this machine, and the pull request says so.

## 1. Merge and tools (`apply`)

- [ ] 1.1 Once `rebuild-nave` has landed, merge `main` into the branch. If it has not landed, stop and report. Look whether the plan still fits: names of functions, entries that wait for the ground, numbers of cameras.
  Verify: `git merge-base --is-ancestor origin/main HEAD` exits 0, `grep -c '' openspec/changes/archive/*-rebuild-nave/tasks.md` finds the file, and `openspec validate rebuild-surroundings --strict` passes.
- [ ] 1.2 Write down the baseline: seconds of a build, triangles of the church, time and peak memory of the full check, its reasons that name the ground, the size of `church.blend`, and the last run of the gates. Write `out/parts-before.toml` from the list that the user approved last.
  Verify: `nix develop --command uv run python -m rebuild build --twice` finds no difference, `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0, and `git show dfee269:rebuild/church/parts.toml | cmp - out/parts-before.toml` prints nothing. If a build takes more than 60 s, report it to the parent before 1.3 (design 12).
- [ ] 1.3 Write tests for copies, one for each scenario of `rebuild-assembly`, in `tests/test_rebuild_assembly.py`, `tests/test_rebuild_checks.py`, those with Blender marked `blender`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py tests/test_rebuild_checks.py -k copies` fails.
- [ ] 1.4 Build `site.add_copies`, the record of templates and copies in `church.npz`, their boxes in the check and their comparison in `--twice` (design 8). Let `build` print the three numbers of triangles and the seconds of each region.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py tests/test_rebuild_checks.py -k copies` passes, and all arrays and parts of the church from 1.2 are unchanged but for the new, empty ones.
- [ ] 1.5 Write tests for what lies beyond the scan, in the same files and `tests/test_rebuild_drawings.py`: refused when it is not *invented*, equal distances, thin surfaces and rooms with and without it, not in a comparison picture, in a film picture.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py tests/test_rebuild_checks.py tests/test_rebuild_drawings.py -k beyond` fails.
- [ ] 1.6 Build `site.beyond` (design 9).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py tests/test_rebuild_checks.py tests/test_rebuild_drawings.py -k beyond` passes.
- [ ] 1.7 Write tests for reasons with an end, one for each scenario of `rebuild-checks`, in `tests/test_rebuild_checks.py`, `tests/test_rebuild_parts.py` and `tests/test_rebuild_page.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_parts.py tests/test_rebuild_page.py -k reaches` fails.
- [ ] 1.8 Let a reason for a distance say how far it reaches, and show it in the report, the summary and the page (design 7).
  Verify: the command of 1.7 passes, and `nix develop --command uv run python -m rebuild check --region front --without-pictures` ends with 0 as before.
- [ ] 1.9 Write tests for the share that trees hide and for the end of the ground, with the small house, a tree of copies before it and a piece of land: within the recorded share, above it with camera and both shares named, land without an end, and land that ends too early.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py -k "hide or horizon"` fails.
- [ ] 1.10 Build both checks. Each film camera in `building.toml` may record its share, and *main* one for front and towers as well. Record those of the table of cameras in the design, after measuring them again on the merged church.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py -k "hide or horizon"` passes, and the report has the shares measured again, each within one hundredth of that table or with the reason why not.
- [ ] 1.11 Write tests for the table of heights, one for each scenario of `rebuild-blueprint`, in `tests/test_rebuild_points.py`, and that a region gets it by name and that a damaged one stops the build, in `tests/test_rebuild_assembly.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_points.py tests/test_rebuild_assembly.py -k heights` fails.
- [ ] 1.12 Write `rebuild heights` and hand its tables to regions (design 5), one cube of points in memory at a time.
  Verify: the command of 1.11 passes, and `nix develop --command uv run python -m rebuild heights` of the box of the forecourt every 0.5 m has a median of at most 4.5 mm to the points that it did not use, as in the table of heights in the design.
- [ ] 1.13 Describe copies, *beyond*, reasons with an end, hidden shares, `heights` and how to switch a collection off in `rebuild/README.md`, and the first four with the numbers of design 7, 8, 9 and 12 in a dated entry of `design-blueprint-and-checks.md`.
  Verify: `grep -n "add_copies\|beyond\|reaches\|heights" rebuild/README.md` finds each of the four, and `node scripts/check-arc-status.mjs` passes.
- [ ] 1.14 Run what was touched, commit, and report that group 2 is for `modeller`.
  Verify: `nix develop --command uv run pytest -k rebuild` passes, `nix develop --command pyright` and `nix develop --command ruff check src rebuild tests` are clean, and `git status --short` is empty.

## 2. List, heights, ground and seams (`modeller`)

- [ ] 2.1 Go over the region in close views and views of the points from above and from the sides, and compare with entries 162 to 209. Correct the notes of 162, 165, 166, 167, 168 and 169: set stones, not asphalt. Settle the lantern at the right side, the palms and what else the list lacks (design 1). Add the three entries beyond the scan (design 4). New ones get the next free numbers, with a note.
  Verify: the report lists every find with a picture and what became of it, `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_parts.py` passes, and `git diff origin/main -- rebuild/church/parts.toml` changes neither `reviewed` nor an old number.
- [ ] 2.2 Measure the table of heights every half metre, look at it for steps where cars, people and trunks stood, and measure all seams of design 10 again on the finished church.
  Verify: `nix develop --command uv run python -m rebuild heights` prints the median for each place in the table of heights in the design, none more than 1 mm above it. The report has these, a map of the places without points, and the seams with old and new heights.
- [ ] 2.3 Write the tests of the seams in `tests/test_rebuild_church.py`: along the foot of the church every 10 cm, and at all four side doors. Take the surroundings out of `test_the_empty_regions_of_the_church`, which has no region left and goes (design 14).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k seam` fails on both rear doors with the rough ground.
- [ ] 2.4 Correct the surroundings in `volumes.py`, and build the ground and the large bodies on it, still in plain materials: the sheet, kerbs, both raised paths with the groove, the low step, the ramp, both stairs, the concrete square, the round kerb and the edges of bank and lawns (162, 163, 165, 166, 170 to 176, 179 to 185, 187, 188).
  Verify: the command of 2.3 passes, and `nix develop --command uv run python -m rebuild section --of both` at y -10, -3, 8.5, 27, 36, 50 and x -14, 0, 14 shows both lines within 2 cm wherever paving, path or street has points. The report names the largest gap in each.
- [ ] 2.5 Give the lawn on the right, the bank and the path above it their reasons with an end (design 7), and measure reason 136 and every other one that names the ground again.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` finds each thing of 2.4 with a median of at most 1 cm or within its reason, no other region got worse than in 1.2, and no reason is named as not needed. The report gives the mean difference of both lawns and the bank for each square metre, and none is above 1 cm.
- [ ] 2.6 Look from *door*, *right-side*, *left-side* and both cameras at the back for gaps, light below walls and ground that comes through, commit and report.
  Verify: `nix develop --command uv run python -m rebuild film --only door right-side left-side back-right back-left` lies beside the scan in the report, with a close view of each side door from outside.

## 3. One tree (`modeller`)

- [ ] 3.1 Write tests for growing, one for each scenario of *A plant grows from its numbers*, and one that a seed gives the same tree, in the new file `tests/test_rebuild_trees.py`. They need no Blender.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_trees.py` fails.
- [ ] 3.2 Write the growth in `rebuild/church/surroundings/` without `bpy`, and beside it the wood, the twigs, leaves and bark for Blender (design 2). Build the tree at the right front alone, with the foot, fork, thickness and crown that the scan shows.
  Verify: the command of 3.1 passes, `nix develop --command uv run python -m rebuild view --side right` of its box shows scan and tree beside each other with trunk, fork and outline of the crown within 30 cm, and the tree has at most 60,000 triangles without its copies.
- [ ] 3.3 Look at it from near and far in both lights, and repair what design 2 names: root, bends of the trunk, one shape and one green of the leaves, dead twigs, gaps in the crown. Three rounds at most.
  Verify: `nix develop --command uv run python -m rebuild film --only main right-side` and two near views, one of the trunk and one into the crown, are in the report in both lights beside the scan.
- [ ] 3.4 Commit and report. Say whether near and far picture would be taken for a photo, and if not, why. Group 5 starts only after the parent has said yes.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` finds *main* within its shares, and the report has the seconds of the tree and of a picture before and after.

## 4. Paving, street and concrete (`modeller`)

- [ ] 4.1 Write tests, marked `blender`, for the paving, one for each scenario of `rebuild-kit`, in `tests/test_rebuild_kit.py`, and add the material's name to the vocabulary.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py tests/test_vocabularies.py -k "paving or material"` fails.
- [ ] 4.2 Make the paving in `rebuild/church/kit/ground.py`, with a sample that copies a flower shape and a piece of plain paving of the forecourt.
  Verify: the command of 4.1 passes, `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and the sample lies beside the scan in the report, at 300 pixels for each metre.
- [ ] 4.3 Trace from above in `rebuild/church/outlines/ground.toml`: all seven flower shapes, the borders, patches, earth, missing stones, dark joints, stains, the joints and cracks of paths, ramp and street. Each flower is traced on its own.
  Verify: `nix develop --command uv run python -m rebuild outlines rebuild/church/outlines/ground.toml` draws them over the scan. The report counts them, says which are in doubt, and what was left out because a car, a shadow or leaves made it.
- [ ] 4.4 Put paving, asphalt, earth and concrete on, and finish the borders, kerbs with their dents, round mouths, groove, stairs and path surfaces (162 to 163, 165 to 176, 178 to 180, 183 to 185, 187, 188).
  Verify: `nix develop --command uv run python -m rebuild view --side top --of rebuild` of the forecourt, both sides and the back beside the scan: flowers and borders lie within 3 cm, and no pattern repeats.
- [ ] 4.5 Build the white railings of the ramp and the blue handrails of the stairs, with their feet (177, 186), and the weeds (164).
  Verify: `nix develop --command uv run python -m rebuild view --points` of each railing at 600 pixels for each metre beside the church, and the report says what of the handrails is invented.
- [ ] 4.6 Check, look from *door*, *main*, *right-side* and *air*, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region surroundings --without-pictures` lists entries 162 to 188 as ok, with every thing and thin surface of theirs ok or explained.

## 5. Trees, shrubs, lawns and grass (`modeller`)

- [ ] 5.1 Grow the other six trees and both groups of shrubs, in the three kinds of design 1, each with own numbers (189, 190). Give the left middle tree a crown that keeps to the share of *left-side*.
  Verify: `nix develop --command uv run python -m rebuild check --region surroundings --without-pictures` lists 189 and 190 as ok and every film camera within its share, and both left trees stand beside each other in the report and look different.
- [ ] 5.2 Finish lawns and bank: green, dry grass and red earth where the scan has them, uneven edges, and tufts as in design 7 (181 to 183).
  Verify: `nix develop --command uv run python -m rebuild view --side top --of rebuild` of both lawns beside the scan has bare earth in the same places, and `nix develop --command uv run python -m rebuild film --only right-side back-right back-left` shows no line where the tufts end.
- [ ] 5.3 Look at the trees against the light, at the contact of trunks, tufts and kerbs with the ground, commit and report.
  Verify: `nix develop --command uv run python -m rebuild film --only main right-side left-side back-right back-left` in both lights is in the report beside the scan, and the region has at most 750,000 triangles without copies.

## 6. Beyond the scan (`modeller`)

- [ ] 6.1 Write tests in `tests/test_rebuild_church.py`, without Blender, for the places of the far trees: no shadow on the church, nothing between a film camera and the church, open land behind the spires of *air* (design 4).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k far` fails.
- [ ] 6.2 Lay out the far trees and shrubs in groups, let street, paving and land go on, and hand all of it to `site.beyond`, with its three entries.
  Verify: the command of 6.1 passes, and `nix develop --command uv run python -m rebuild check --without-pictures` finds no film camera that sees an end of the ground, and the same distances and rooms as before this group.
- [ ] 6.3 Look at all nine cameras, *air* first, in both lights: the line where the scan ends, the horizon, tree beside tree, the rods before the land. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild film` draws all nine pictures in both lights, and the report shows them with one sentence each. No comparison picture of `check` shows anything from beyond.

## 7. Rounds (`modeller`)

- [ ] 7.1 Look at all nine pictures in full size, in both lights and beside the scan, and work in at most six rounds. Keep the pictures of each round in `out/church/rounds/surroundings/`.
  Verify: `nix develop --command uv run python -m rebuild film` after each round. The report has a table with the rounds: the three worst faults, what was changed, and what is left.
- [ ] 7.2 Look at the bell chambers and the foot of the front with the finished ground, and measure the four places of design 11 again. Write the values for step 7 into a dated entry of `design-look.md`, with the paving and what the user has not seen yet. Light and church stay as they are.
  Verify: the entry has both rows of values, and `git diff origin/main --stat -- rebuild/for_blender/pictures.py rebuild/church/towers rebuild/church/front rebuild/church/nave rebuild/church/rear_wing` prints nothing but what the parent agreed to.
- [ ] 7.3 Say in one sentence for each of the nine pictures whether it would be taken for a photo at first sight, and if not, what prevents it. List what is invented, in doubt and decided. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0, `build --twice` finds no difference, the budgets of design 12 hold, and `git status --short` is empty.

## 8. Limits, faults, whole-change check (`apply`)

- [ ] 8.1 Run the full check, and write down its time, its peak memory, the seconds of each region, the size of the church file, and the time of one film picture with and without the graphics card. Compare them with design 12, and look at every failure and reason of the surroundings.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0 within 15 minutes and 10 GB, `check` then draws the pictures, the church builds in at most 90 s and the surroundings in at most 30 s more, one film picture takes at most 30 s and with `CUDA_VISIBLE_DEVICES=-1` at most 5 min, and the report has the table with median and share for each region.
- [ ] 8.2 Build in the six faults of design 14, one after the other, look for each, and take each out again.
  Verify: `check`, `build --twice` or `nix develop --command uv run pytest tests/test_rebuild_church.py -k seam` fails for each of the six and names the right entry, door, camera or part. Quote the values. Afterwards `git diff --stat` is empty.
- [ ] 8.3 Decide whether a limit changes, by the rule of design 14, and write a dated entry with the values into `design-blueprint-and-checks.md`. If one changes: first a test with its new border, then the code, then the delta in this change.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_thin.py` and `openspec validate rebuild-surroundings --strict` pass, and the entry quotes the values of 8.1 and 8.2.
- [ ] 8.4 Let the test of the real church in `tests/test_rebuild_church.py` ask for the surroundings as well: every entry with as many things as places, a material for every part, at most 800,000 triangles without copies, 250,000 in templates and 200,000 copies. The church keeps its 3.2 million without the surroundings.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_assembly.py` passes. The test fails while one flower shape is left out, and while the limit for the surroundings is 1,000.
- [ ] 8.5 Write what `modeller` decided into `docs/arcs/open/agent-rebuild/`, in a document named by its day and `-surroundings.md`, like that of the front: invented, in doubt, decided. Say plainly how much of each film picture is invented land.
  Verify: every entry of the surroundings that `parts.toml` calls *invented* or *partly seen* is in it, and `node scripts/check-arc-status.mjs` passes.
- [ ] 8.6 Make the review page with `--since`. It is not published.
  Verify: `nix develop --command uv run python -m rebuild page --since out/parts-before.toml` writes it, and its step `Changes` has a card for the paving and for each new or corrected entry. Look at it at the width of a phone: no picture is empty, cut off or older than the church, and the three entries beyond the scan show a picture in which one sees them.
- [ ] 8.7 Go through every scenario of this change's specs and name the test that asserts it. Say in the report which requirements only this machine has proven.
  Verify: the report lists each line that `grep -rn "#### Scenario" openspec/changes/rebuild-surroundings/specs` prints, with its test.
- [ ] 8.8 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped, `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, and `git diff --stat origin/main -- src pyproject.toml uv.lock` prints nothing.

## Workflow follow-up

- The parent starts group 1 only after `rebuild-nave` has landed, and gives each agent the lock for heavy commands.
- After group 3 the parent looks at the tree near and far and decides whether group 5 may start. Group 4 does not wait for that.
- Before the worktree is returned, the parent copies `film/`, `rounds/`, `outlines/`, `samples/`, `pictures/`, `page/`, `church.blend`, `church.json`, `church.npz` and `checks.json` of the output folder to `out/church/` of the main checkout.
- The parent merges without asking once all checks on GitHub are green, as `arc.md` says.
- The archive step notes in `docs/arcs/open/agent-rebuild/arc.md` that the surroundings are built, and that the user judges the finished church next.
