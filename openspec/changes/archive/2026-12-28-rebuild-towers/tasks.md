# Tasks

Baseline at `ba05617`: the last run of `sh scripts/project.sh gates` on the front's branch was fully green, 1,881 passed in 14 min 20 s, and `--ci` 1,694 passed with 187 left out. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The gates" are `sh scripts/project.sh gates`. "The output folder" is `out/church/` of the worktree. It holds the blueprint; if that is missing, stop and say so. Pictures from planning are in `out/church/plan-towers/`. The scan and the main checkout with its `out/` are read only.

**Owners:** groups 1 and 8 are for `apply`, groups 2 to 7 for `modeller`, one group and one agent at a time. An owner stops at the end of its group, commits and reports. After each of groups 2 to 7 the parent session looks at the pictures, hands weak work back or gives out the next group.

**Nobody asks the user anything** (design 1). Decide by the scan and the agreed design, and write the decision and its reason into the report.

**Every group of `modeller` ends the same way:** `nix develop --command uv run python -m rebuild build --twice` finds no difference, `ruff`, `pyright` and the tests of the files it touched are clean, and the full gates run after its last change of code. The report shows close pictures of both towers beside the scan from the same place, the measures of both towers side by side, the triangles of each new part, and what is invented, in doubt and decided. It says for each row of design 11 and of the front's design 13 what was found.

**While the towers are unfinished** `check` ends with 1, because entries are missing. The Verify of groups 2 to 5 says which lines have to be right.

**What CI cannot prove:** it has no Blender, no scan and no GPU. It sees the tools and that the scripts can be read, and nothing of how the towers look or how near they are to the scan. These proofs exist only on this machine, and the pull request says so.

## 1. Tools, kit and output folder (`apply`)

- [x] 1.1 Bring the output folder up to date (design 14): build the church, run the full check with its pictures, and make the page. Write `out/parts-before.toml` from the list that the user approved last.
  Verify: `nix develop --command uv run python -m rebuild build --twice` finds no difference, `check` ends with 0 with the front at 0.095 cm and 96.0 %, and `git show dfee269:rebuild/church/parts.toml | cmp - out/parts-before.toml` prints nothing.
- [x] 1.2 Write tests for `view --points`, one for each scenario of `rebuild-blueprint`, in `tests/test_rebuild_drawings.py`: the wire, what lies behind, the same corner as in the mesh, the gap, and both refusals. Points and mesh of the small house do not differ, so the test makes its own points.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_drawings.py -k points` fails, because the option does not exist.
- [x] 1.3 Write `view --points` (design 4), one cube in memory at a time.
  Verify: the command of 1.2 passes. `nix develop --command uv run python -m rebuild view --points --side back` of a box of 1.6 m around the clamp of the left conductor, x -11.08 to -10.93 and z 13.12 to 13.35, shows an upright magenta strip with slanting branches. Quote its time, and time and peak memory for the whole front.
- [x] 1.4 Write tests for the distance of each thing in `tests/test_rebuild_checks.py`, one for each scenario of `rebuild-checks`, and for the reason that names an entry in `tests/test_rebuild_parts.py`. In `tests/test_rebuild_page.py`: a failed thing is shown with its median.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_parts.py tests/test_rebuild_page.py -k thing` fails.
- [x] 1.5 Measure and judge each thing (design 5), in `rebuild/checks.py`, the reasons, the summary and the page. Give entry 13 its reason, and write the limit with the table of design 5 as a dated entry into `design-blueprint-and-checks.md`.
  Verify: the command of 1.4 passes. `nix develop --command uv run python -m rebuild check --region front --without-pictures` ends with 0, names the left leaf of the main door with about 1.35 cm and its reason, and no other thing. If another one fails, stop and report it.
- [x] 1.6 Move the builders of uneven bodies and the putting on of marks from `rebuild/church/front/` into the kit (design 8). Tables of measured numbers stay with the front. Keep a copy of `church.npz` and `church.json` from 1.1.
  Verify: after `nix develop --command uv run python -m rebuild build` every array of `church.npz` and all of `church.json` are equal to the copies, and `nix develop --command uv run pytest tests/test_rebuild_assembly.py tests/test_rebuild_church.py tests/test_rebuild_faces.py` passes.
- [x] 1.7 Write tests, marked `blender`, for the panes of a round window, one for each scenario of `rebuild-kit`, in `tests/test_rebuild_kit.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py -k pane` fails on the light pane.
- [x] 1.8 Let `round_window` take a word for each pane (design 8), and add a sample of a tower window with light panes. The approved sample stays.
  Verify: the command of 1.7 passes, `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and the picture of the sample *tower-window* is the same as before.
- [x] 1.9 Describe `view --points`, what a gap means, the distance of each thing and the new places of the builders in `rebuild/README.md`. Look for loose ends of the front that point at the moved files.
  Verify: `nix develop --command uv run python -m rebuild view --help` names the option, and `grep -rn "front.bodies\|front.traced" rebuild tests` prints nothing.
- [x] 1.10 Run everything, commit, and report that group 2 is for `modeller`.
  Verify: the gates exit 0, and `git status --short` is empty.

## 2. List, seams and large shapes (`modeller`)

- [x] 2.1 Go over both towers in close views and in views of the points, from the ground to the rods, and compare with entries 39 to 80 and 211. Name what the list does not have, such as ropes, hooks or cables. A thing gets the next free number from 216 on with a note, a mark is kept for group 6. Check the table of design 3.
  Verify: the report lists every find with a picture and what became of it, `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_parts.py` passes, and `git diff ba05617 -- rebuild/church/parts.toml` changes neither `reviewed` nor an old number.
- [x] 2.2 Settle 50 and 51 with the points and the colours (design 1): the colour of the foot of the bell chambers, and with it 215, and whether the corner stones are painted. Write the result into the notes of the entries.
  Verify: the report shows both bands and a known white and blue wall from the same kind of photo with their values, and a section through a corner made with `nix develop --command uv run python -m rebuild section`.
- [x] 2.3 Measure each face of shaft and bell chamber of both towers on its own, and every seam of design 6. First adapt the tests that compare the volumes, then correct `rebuild/church/volumes.py`. The rough shapes follow.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py` fails before the volumes change and passes after it. The report has a table with the old and new value of each shared number and the section that it comes from.
- [x] 2.4 Write the test that both sets of measures share no table (design 2). Take the towers out of `test_the_empty_regions_of_the_church` in `tests/test_rebuild_assembly.py`, which fails as soon as the towers build a part.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k measures` fails while there are no measures, or while one table is copied.
- [x] 2.5 Build the large shapes of both towers without details: plinths, shafts with their panels and window holes, large cornices, bell chambers with their openings, rooms and ceilings, gabled roofs, drums and spires (39, 41, 42, 47, 49, 52, 53, 54, 57, 58, 60, 61).
  Verify: `nix develop --command uv run python -m rebuild section --of both` at z 3, 7, 10, 13, 15, 19 and 23 and through the middle of each tower both ways shows both lines within 2 cm wherever the scan has points from the ground. The report names the largest gap in each.
- [x] 2.6 Check, look at both towers in grey, overcast and late afternoon from *main*, *straight-on* and *air* beside the scan, and look for light that comes through a closed wall or roof. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region towers --without-pictures` lists the entries of 2.5 as ok, every thing of theirs with a median of at most 1 cm or an explained reason, and `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_assembly.py` passes.

## 3. Shafts and large cornices (`modeller`)

- [x] 3.1 Give plinths, shafts and panels their waves, worn edges and round upper edge, and build the narrow mouldings and the blue fields (39 to 42, 44 to 46). Look at what entry 44 is before it is built.
  Verify: `nix develop --command uv run python -m rebuild section --of both` at z 1.5, 5, 9 and 10.5 on both towers shows both lines within 2 cm.
- [x] 3.2 Build the four round windows with three by three panes, each measured on its own, with its light, broken or open panes (43).
  Verify: `nix develop --command uv run python -m rebuild view` of each at 500 pixels for each metre beside the scan: the same panes are light. The report says which are seen, and what leaves hide on the right side.
- [x] 3.3 Write tests, marked `blender`, for the crumbled edge, one for each scenario of `rebuild-kit`, in `tests/test_rebuild_kit.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py -k crumbled` fails.
- [x] 3.4 Write the builder of the crumbled edge with a sample, and build the large cornices with their returns over the front and their mortar tops (47, 48).
  Verify: the command of 3.3 passes, `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and views of both lips at 300 pixels for each metre stand beside the scan in the report, with the places where lime is missing.
- [x] 3.5 Settle the seam at the right tower: the scored lines of the front wall and the cement beside it (design 6). Correct the front only there.
  Verify: `nix develop --command uv run python -m rebuild view --points` of x 6.3 to 7.5, z 0.8 to 11.2 beside the church, and `check --region front --without-pictures` still ends with 0.
- [x] 3.6 Check, look from *main*, *straight-on* and *door* at both towers and the ends of the cornices, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region towers --without-pictures` lists entries 39 to 48 as ok, with every thin surface and thing of theirs ok or explained.

## 4. Bell chambers (`modeller`)

- [x] 4.1 Settle entries 72 and 67 with sections and views of the points from above, from the front and from the side (design 1). Correct names, places and notes. Look for ropes and wires in the same views.
  Verify: `nix develop --command uv run python -m rebuild view --points --side top` and `section` of both places are in the report with the decision, and `nix develop --command uv run pytest tests/test_rebuild_parts.py tests/test_rebuild_church.py` passes.
- [x] 4.2 Finish the chambers outside: walls, foot, painted corner stones with their joints, the edges of the openings and the narrow mouldings (49 to 52, 55). Count the stones of each corner on each tower.
  Verify: `nix develop --command uv run python -m rebuild view` of each of the four faces that a film camera sees, at 200 pixels for each metre beside the scan: the number of stones is the same and their borders lie within 2 cm at five places that the report lists.
- [x] 4.3 Finish the rooms and ceilings (53, 54), and build beams, bells, clapper, yokes, arms and what 72 is (64 to 70, 72). What the scan does not show is simple and marked.
  Verify: `nix develop --command uv run python -m rebuild section --of both` through each bell shows its rim and wall within 2 cm where the scan has points. The report says for each thing what is measured and what is invented.
- [x] 4.4 Look into and through the chambers: *belfry*, and a view from the forecourt into the right one. Light falls through the openings, no wall is thinner than it is, nothing floats, and nothing behind is seen that is not there. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild film --only belfry` beside `film --scan --only belfry`, and `check --region towers --without-pictures` lists entries 49 to 55, 64 to 70 and 72 as ok, with every thin surface and thing of theirs ok or explained.

## 5. Gables, spires and irons (`modeller`)

- [x] 5.1 Build the gabled cornices with their mitres, the roofs behind them, the drums with their cornices, the feet, the spires and the balls (56 to 62).
  Verify: `nix develop --command uv run python -m rebuild section --of both` at z 18, 19.5, 20.2, 21, 22, 24 and 25.4 on both towers shows both lines within 2 cm where the scan has points, and the medians of both spires are at most 1 cm.
- [x] 5.2 Build the rods, the right one with its bent tip, and the loose wire (63, 76), from the points.
  Verify: `nix develop --command uv run python -m rebuild view --points` of both rods from the front and from the side beside the church, at 600 pixels for each metre.
- [x] 5.3 Follow both conductors from the spire down to their ends, from two directions of sight for each stretch, and build them with the seen and the added clamps, the short irons and the level pieces (73 to 75, 77, 78, 211).
  Verify: the report has a table with the stretches: place, how it is seen, and how sure. `nix develop --command uv run python -m rebuild check --region towers --without-pictures` lists these entries as ok.
- [x] 5.4 Look for irons that float, end in the air or cut through a wall, look from *straight-on*, *air* and *belfry*, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region towers --without-pictures` lists all entries but 79 and 80 as ok, and the report shows a cut-out of each clamp's foot on its wall.

## 6. Marks (`modeller`)

- [x] 6.1 Trace the outlines of design 9 for shafts, bell chambers and cornice tops of both towers, and put them on with the kit's cracks, tones and paint (79, 80 and what has no entry). Leave out what design 3 names.
  Verify: `nix develop --command uv run python -m rebuild outlines` for each file draws them over the scan. The report counts them, says which are in doubt and what was decided, and what was left out and why.
- [x] 6.2 Lay the soft tones by hand, and the joints of the corner stones, on both towers and inside the chambers.
  Verify: `nix develop --command uv run python -m rebuild view --of rebuild` of each face beside the scan. No mark looks drawn with a pen, no cement is blotchy, and no two marks are alike or stand in a row.
- [x] 6.3 Check the whole region, commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region towers` ends with 0, and each new reason in `rebuild/church/reasons.toml` names what in the scan causes it. The towers have at most 700,000 triangles.

## 7. Rounds (`modeller`)

- [x] 7.1 Draw *main*, *straight-on*, *belfry* and *air* overcast and at 4300 K, look at each in full size and beside the scan from the same camera, and work in at most six rounds (design 11). Keep the pictures of each round in `out/church/rounds/towers/`.
  Verify: `nix develop --command uv run python -m rebuild film --only main straight-on belfry air --light overcast` and `--kelvin 4300` after each round. The report has a table with the rounds: the three worst faults, what was changed, and what is left.
- [x] 7.2 Put both towers side by side, one mirrored, and look at the front and the towers as one building: the same white, the same blue, the same wear and the same sharpness of edges. Look at *right-side* and *door* as well.
  Verify: the pictures made with `nix develop --command uv run python -m rebuild film --only right-side door` and the pair of towers are in the report, with what differs between them and what the scan says to it.
- [x] 7.3 Say in one sentence for each of the six pictures whether it would be taken for a photo at first sight, and if not, what exactly prevents it and which later step brings it. List what is invented, what was in doubt and what was decided. Commit and report.
  Verify: `nix develop --command uv run python -m rebuild check --region towers` and `--region front` end with 0, `build --twice` finds no difference, the towers have at most 700,000 triangles, and `git status --short` is empty.

## 8. Limits, candidates of light, whole-change check (`apply`)

- [x] 8.1 Run the full check, and write down its time, its peak memory and the time of one build. Compare them with design 12, and look at every failure and reason of the towers in a section.
  Verify: `nix develop --command uv run python -m rebuild check --without-pictures` ends with 0 within 15 minutes and 10 GB, `check` then draws the pictures, one build takes at most 90 s, and the report has the table with median and share for each region and the ten worst things.
- [x] 8.2 Build in the five faults of design 10, one after the other, check, and take each out again.
  Verify: `nix develop --command uv run python -m rebuild check --region towers --without-pictures` ends with 1 for each of the five and names the right entry or thing. Quote the values, and those of the region beside them. Afterwards `git diff --stat` is empty.
- [x] 8.3 Decide by design 10 whether a limit changes, and write a dated entry with the values into `design-blueprint-and-checks.md`. If one changes: first a test with its new border, then the code, then the delta of `rebuild-checks` in this change.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py tests/test_rebuild_thin.py` and `openspec validate rebuild-towers --strict` pass, and the entry quotes the values of 8.1 and 8.2.
- [x] 8.4 Let the test of the real church in `tests/test_rebuild_church.py` ask for the towers as well: every entry with as many things as places, a material for every part, at most 700,000 triangles, and at most 1.2 million for the whole church.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py tests/test_rebuild_assembly.py` passes. The test fails while the clamps are left out, and while its limit for the towers is 1,000.
- [x] 8.5 Draw the three candidates of warmth from *main* and *straight-on* with finished towers, and one sheet with all six for a phone, 1080 pixels wide. Measure blue, white and red as in `design-look.md`, and write a dated entry there. 3700 K stays recorded, and 4300 K stays the recommendation unless the pictures speak against it.
  Verify: `nix develop --command uv run python -m rebuild film --only main straight-on --kelvin 3700 4300 5000` writes six pictures, and `git diff ba05617 -- rebuild/for_blender/pictures.py rebuild/church/building.toml` is empty.
- [x] 8.6 Write what `modeller` decided into `docs/arcs/closed/2026-12-29-agent-rebuild/`, in a document named by its day and `-towers.md`, like that of the front: invented, in doubt, decided. Say there what became of 50, 51, 67, 72 and 215, and correct the front's document where it calls 215 in doubt.
  Verify: every entry of the towers that `parts.toml` calls *invented* or *partly seen* is in it, and `node scripts/check-arc-status.mjs` passes.
- [x] 8.7 Make the review page with `--since`. It is not published.
  Verify: `nix develop --command uv run python -m rebuild page --since out/parts-before.toml` writes it, and its step `Changes` has a card for 14, 37, 215 and each new or corrected entry of the towers. Look at it at the width of a phone: no picture is empty, cut off or older than the church.
- [x] 8.8 Go through every scenario of this change's specs and name the test that asserts it. Say in the report which requirements only this machine has proven.
  Verify: the report lists each line that `grep -rn "#### Scenario" openspec/changes/rebuild-towers/specs` prints, with its test.
- [x] 8.9 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped, `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, and `git diff --stat ba05617 -- src pyproject.toml uv.lock` prints nothing.

## Workflow follow-up

- Before the worktree is returned, the parent copies `film/`, `rounds/`, `outlines/`, `samples/`, `pictures/`, `page/`, `church.blend`, `church.json`, `church.npz` and `checks.json` of the output folder to `out/church/` of the main checkout.
- The parent merges without asking once all checks on GitHub are green, as `arc.md` says.
- **After the merge the parent closes #50**, with a comment that names this change. `finish` closes only #58.
- The archive step notes in `docs/arcs/closed/2026-12-29-agent-rebuild/arc.md` that the towers are built and that 50, 67, 72 and 215 are settled. "Front and towers, judged by the user" is the next step and stays open. `amendments` stays 0.
- The parent shows the user front and towers, the sheet of warmths and the page. After their choice one constant changes, in a change of its own.
