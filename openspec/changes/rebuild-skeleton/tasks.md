# Tasks

Baseline at `af70962`: `sh scripts/project.sh gates` is fully green, 1,216 passed in 5 min 24 s. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The gates" are `sh scripts/project.sh gates`. Main checkout: `/home/nixos/lidar-to-3d`. The scan is `data/boa_morte/raw/boa_morte.ply` there and today's model `out/church.glb`; both are only read.

**Owners:** groups 1 to 10 and 13 are for `apply`, group 11 for `modeller`, group 12 for the parent session with the user (design 10). `apply` stops after group 10, commits and reports. It stays one change; the tools and the church's content are separate commits, as decided with the user.

## 1. The folder and its gates

- [x] 1.1 Add `rebuild/` with `__init__.py` and a `__main__.py` that lists its commands. Extend `scripts/project.sh` (both `ruff` calls), `pyproject.toml` (pyright's `include`, pytest's `pythonpath`) and the lint row of the playbook in `CLAUDE.md` to it. Add Pillow to the `dev` group.
  Verify: `nix develop --command uv lock`, then `sh scripts/project.sh setup` and `sh scripts/project.sh gates` pass. With an unused import and then a wrong type put into `rebuild/__init__.py`, `sh scripts/project.sh gates --ci` fails each time; both are removed again.
- [x] 1.2 Test in `tests/test_rebuild_package.py` that the built wheel contains no file of `rebuild/` and that Pillow is not among the package's dependencies.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_package.py` passes, and fails while Pillow is temporarily moved to `dependencies`.
- [x] 1.3 In `openspec/config.yaml`, through the `openspec` skill: extend the design rules on `bpy`, on Blender's flags and on Open3D's readers to `rebuild/`, with `rebuild/for_blender/` and the region scripts as the places where `bpy` is allowed. Add *blueprint*, *church frame*, *parts list*, *volumes* and *region* to the vocabulary, one line each.
  Verify: `openspec instructions design --change rebuild-skeleton --json` shows the new rules and words.
- [x] 1.4 Add `rebuild` to `area` in `.raise.json`. The label exists on GitHub. No other file lists the areas: `scripts/raise-issue.mjs` reads them from there.
  Verify: `node -p "require('./.raise.json').area.join()"` prints `ingest,meshing,texturing,export,infra,rebuild`, and `gh label list --search rebuild` shows the label.

## 2. The small house and the frame

- [x] 2.1 Write `tests/rebuild_scene.py` and `tests/small_house/building.toml` (design 12): a house of 6 by 8 m with a ledge, two bells, a conductor, five windows and a tree; its scan turned by 44.3 degrees and away from the origin, with 20 to 99 points per square on the ledge and 100 or more on the walls; its surface as a GLB with the pipeline's shift. Test the scene itself: size, points per square, the GLB read back.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_scene.py` passes.
- [x] 2.2 Write `tests/test_rebuild_frame.py` for the first two requirements of `rebuild-blueprint`: origin within 2 cm, front within 0.05 degrees, a second measurement that reports a difference and changes nothing, and `--write`. Also a `building.toml` with a missing or unknown key, refused with the key's name.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_frame.py` fails because `rebuild.frame` does not exist.
- [x] 2.3 Write `building.py`, `frame.py` and the command `frame` (design 2).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_frame.py` passes.

## 3. The scan's points

- [x] 3.1 Write `tests/test_rebuild_points.py`: every finite point is kept with its colour, also with 3 that are not finite; boxes inside one cube, across several, on a border and empty, compared with a plain filter; a scan with another number of points than recorded is refused before anything is written; a stamp of another frame is refused with the command that helps; an interrupted run leaves no blueprint that looks complete.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_points.py` fails because `rebuild.points` does not exist.
- [x] 3.2 Write `points.py` and the stamp in `blueprint.py` (design 3).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_points.py` passes.

## 4. Views and sections

- [x] 4.1 Write `tests/test_rebuild_drawings.py`: the outline of a level and an upright section measures the house within 1 cm; the points near the cut are drawn; scan and rebuild 5 cm apart in one section are 5 cm apart in the picture; grid lines are at whole metres; the pixel of a place for all five sides. Marked `blender`: a corner of the house is drawn within 2 pixels of where the calculation puts it, for all five sides, and pictures in colour and grey are not blank, also with the GPU hidden from Blender.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_drawings.py` fails because `rebuild.drawings` does not exist.
- [x] 4.2 Write `surface.py`, `drawings.py`, `for_blender/scan_file.py`, `for_blender/pictures.py` and the commands `blueprint`, `view` and `section` (design 4).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_drawings.py` passes. Look at one view of each side and two sections of the house, and say in the report what they show.

## 5. The parts list

- [x] 5.1 Write `tests/test_rebuild_parts.py` for every requirement of `rebuild-parts-list` except the build's refusal: each refusal names the entry and what to fix. Pin the regions and the words for `action` and `seen` in `tests/test_vocabularies.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_parts.py tests/test_vocabularies.py` fails because `rebuild.parts` does not exist.
- [x] 5.2 Write `parts.py` (design 5) and the list of the small house.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_parts.py tests/test_vocabularies.py` passes.

## 6. The assembly

- [x] 6.1 Write `tests/test_rebuild_assembly.py` for every requirement of `rebuild-assembly`. Unmarked: comparing two results, equal and with one part moved, renamed, marked differently, or with another material value; imports between regions, found by reading the source. Marked `blender`: the small house built from empty regions, with one region built, twice; refusals for a part without a number, an image, a linked file, a failing region, and a list that was not reviewed; noise with the clock as its seed is found.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py` fails because `rebuild.assembly` does not exist.
- [x] 6.2 Write `assembly.py`, `for_blender/build.py`, the command `build` with `--twice` (design 6 and 7), and the volumes and regions of the small house.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py` passes.
- [x] 6.3 Add the five empty regions of the church in `rebuild/church/regions/`, and `rebuild/README.md`: the commands, what a region script may do, how to set seeds, and where files go.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py` passes with the church's regions included in the test of imports.

## 7. The checks

- [x] 7.1 Write `tests/test_rebuild_checks.py` for the parts list, the distance and the reasons in `rebuild-checks`, on generated `church.npz` files: a missing conductor, a bell 50 cm off, a thing 30 cm off whose entry allows 50 cm, four of five windows, a sixth window, the tree built, an entry wrongly called *seen*, a wall not built, the tree's points left out, a rough region, a reason given, a reason not needed, and the exit codes.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py` fails because `rebuild.checks` does not exist.
- [x] 7.2 Write `checks.py` and the command `check` (design 8).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py` passes.
- [x] 7.3 Write `tests/test_rebuild_thin.py`: squares with 100, 99, 20 and 19 points; a ledge that curves up to 13 cm towards the wall fails while its region passes; the same ledge within 2 cm passes; a surface of four squares, all off, is listed as small and the command succeeds; one of five squares with three off fails, and the command with it; a surface at 45 degrees is measured along its normal; the result is the same however the points are divided into cubes.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_thin.py` fails because `rebuild.thin` does not exist.
- [x] 7.4 Write `thin.py` (design 8).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_thin.py` passes.
- [x] 7.5 Run `thin.py` on the two towers of the trial with a throwaway script in the worktree's `out/`: points from `out/tower-test/pack/scan_points.npz`, models from `run_2/tower.blend` and `run_3/tower.blend` in the main checkout, read only.
  Verify: `nix develop --command uv run python out/<script>` shows the ledge of run 3 (`cornice/weathering`, facing up) failing and that of run 2 passing. Quote the numbers next to those in design 8 and explain a difference of more than a tenth.
- [x] 7.6 Add the pictures from fixed cameras to `check`, with a test marked `blender`: the grey pictures of the small house and of an exact copy of its scan cover the same pixels, but for 1 % at the edges. The scan's pictures are made again only when a camera changes.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_checks.py` passes.

## 8. The review page

- [x] 8.1 Write `tests/test_rebuild_page.py` for `rebuild-review-page`: every address in the page is a file in its folder, an anchor or the credit's link; every entry is in the list and marked in a picture; every tapped number leads to an entry that exists; a hidden place is marked as hidden; numbers do not cover each other; a failure shows its reason or that it is open; a thin surface of four squares is among the small ones; the credit; each of the three limits; text from the list with `<` and `&` is shown as written.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_page.py` fails because `rebuild.page` does not exist.
- [x] 8.2 Write `page.py` and the command `page` (design 9).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_page.py` passes.
- [x] 8.3 Open the small house's page from disk in a browser with the network off, 1280 and 390 pixels wide, in light and dark. Tap a number, look at the list, the pairs and the checks, and fix what looks off.
  Verify: `npx -y chrome-devtools-axi` screenshots at both widths show it, and at 390 pixels `document.documentElement.scrollWidth` is 390. Say in the report what was fixed.

- [x] 8.4 Open the page with the questions (design 9): extend `tests/test_rebuild_parts.py` and `tests/test_rebuild_page.py` for the scenarios of *An entry can ask the user* and *The page opens with what the user has to decide*, then read `question`, `question_side` and `question_box` in `parts.py` and write the section `Please decide` in `page.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_parts.py tests/test_rebuild_page.py` fails first because the list refuses `question`, then passes.
- [x] 8.5 Let close pictures carry the numbers (design 9): tests for the scenarios of *Close pictures carry the numbers*, then `region` for a view in `building.toml`, the rule in `find_marks`, a heading for each region and the links at the top. Give each close view of the church its region.
  Verify: the same command fails first because the file refuses `region`, then passes. Count the numbers on each whole side of the church before and after. Delete the staged finding `.raise/02`.
- [x] 8.6 Write the 15 open questions into `rebuild/church/parts.toml` without changing an `action` or setting `reviewed`, run `build --twice`, `check` and `page`, and look at every card and at the whole page at 1280 and 390 pixels, light and dark. Choose another side or box where a card does not show its thing clearly.
  Verify: the page has 15 cards, `document.documentElement.scrollWidth` is 390 at 390 pixels, `git diff -G"^action|^reviewed" 6f1fd2f -- rebuild/church/parts.toml` shows nothing, and `sh scripts/project.sh gates` passes. Say which cards stay unclear.
- [x] 8.7 Put Chromium and Playwright into the dev shells and the `dev` group (design 12), so that the page can be tested in a browser.
  Verify: `sh scripts/project.sh setup` and `sh scripts/project.sh setup --ci` succeed, a test that opens the small house's page passes in both shells, and `nix path-info --derivation -r .#devShells.x86_64-linux.ci | grep -ci blender` still prints 0.
- [x] 8.8 Divide the page into steps, first without script (design 9): tests for the sections and their addresses, the bar, `claude:search` after the title, the hash of the list, whole sides in the step of the entry's region, numbers that do not cover each other at either size, folded tables. Then `page.py` and `page.css`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_page.py` fails first because the page has no step `#front`, then passes.
- [x] 8.9 Write `tests/test_rebuild_review.py`, in a real browser at 390 x 844 and 1280 x 800, for *One step at a time*, *Questions are answered one after the other*, *One picture of a region at a time*, *Every entry and every region can be judged*, colour or grey, and light and dark. Then `page.js`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_review.py` fails first because the page has no script, then passes.
- [x] 8.10 Keep the answers (design 9): tests for *Answers are not lost* and *What arrives does not disturb* with a false `window.claude` that is late, that has no database, that fails to write, and one with only a cached copy. Then the storing in `page.js`.
  Verify: the same command fails first because a reloaded page has no answers, then passes.
- [x] 8.11 The summary and `Copy my answers`: tests for *The answers at a glance*, then the code.
  Verify: the same command fails first because the summary is empty, then passes.
- [x] 8.12 Write the church's page again and go through every step by hand in headless Chromium at 390 x 844 and 1280 x 800, light and dark: answer, reload, go back, use the keyboard, copy. Look at a screenshot of every step at both sizes and fix what looks off.
  Verify: the height of every step at 390 pixels, the number of files and the size are in the report, no step is wider than the screen, `git diff 0f19164 -- rebuild/church/parts.toml` shows nothing, and `sh scripts/project.sh gates` passes, also with `--ci`.
- [x] 8.13 Compare two parts lists and show the changes as the page's first step (design 9): tests for *What changed since an earlier list*, then `changes.py`, `--since` and the cards in `page.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_changes.py tests/test_rebuild_page.py` fails first because there is no `--since`, then passes.
- [x] 8.14 Judge the changes, approve the list and treat old answers by what changed: browser tests at 390 and 1280 pixels for *Changes are judged one after the other*, *The user approves the list* and *Answers to an earlier list are judged by what changed*, then `page.js` and `page.css`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_review.py` fails first, then passes, and no test that was there before is changed.
- [x] 8.15 Write the church's page with the list of `f9fa7c7` as the earlier one, go through it in a browser at both sizes with answers like the live ones, and look at the screenshots. Update `rebuild/README.md` and delete the staged finding `.raise/01`.
  Verify: the number of cards equals the number of entries that differ, no step is wider than the screen, `git diff 74fa8f8 -- rebuild/church/parts.toml` shows nothing, and `sh scripts/project.sh gates` passes, also with `--ci`.

## 9. The modelling agent

- [x] 9.1 Write `.claude/agents/modeller.md`: `model: opus`, `effort: xhigh`, `background: true`, `disallowedTools: Monitor, Workflow`. It works on one group of one change in the given worktree and writes large files only to the output folder it is given. Its rules: the scan decides size and position, the agent decides what a thing is; measure before modelling; list small things from close views before building; mark what is invented and say so; set every seed; nothing of the scan in the church; look at every picture next to the scan; no other agents, no internet, no assets from elsewhere; pause instead of guessing. Its report: what was done with the evidence, what is weak, what was invented, open questions.
  Verify: `head -8 .claude/agents/modeller.md` shows the fields, and every command that the file names runs with `--help`.
- [x] 9.2 Update `CLAUDE.md`: a row for `xhigh` in the routing table, `modeller` in the list of definitions, the rule for groups that name an owner and how the parent makes the definition available (design 10), and a row in the playbook for the church: `uv run python -m rebuild build --twice`, then `check` and `page`, and look at the pictures.
  Verify: `git diff CLAUDE.md` shows these and nothing else, and `git diff --stat af70962 -- .claude/commands .claude/agents` lists only `modeller.md`.

## 10. The tools on the church

- [x] 10.1 Write `rebuild/church/building.toml`: title, credit, scan, the boxes for measuring, five sides as views and the eight cameras. Measure and record the frame.
  Verify: `nix develop --command uv run python -m rebuild frame --scan <scan> --model <church.glb>` reports a difference below 1 mm and 0.001 degrees from the record. Compare with the values in design, Context; explain more than 2 cm or 0.05 degrees.
- [x] 10.2 Make the blueprint of the church and measure time and peak memory of all processes together.
  Verify: `nix develop --command uv run python -m rebuild blueprint --scan <scan> --model <church.glb>` ends with 177,481,850 points, below 6 GB of memory. Look at every standard view and at four sections, and say what they show.
- [x] 10.3 Run everything so far, commit, and report to the parent that group 11 is for `modeller`.
  Verify: `sh scripts/project.sh gates` and `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exit 0, and `git status --short` is empty.

## 11. The church's list and rough shapes (`modeller`)

- [x] 11.1 Write `tests/test_rebuild_church.py`, which needs neither scan nor Blender: the list is valid and has entries in every region and left-out ones; the middle of every place to be built lies in the zone of its region; the volumes have rough shapes for all five regions, each closed and facing outwards; the zones do not overlap; the shared dimensions agree with the shapes.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py` fails because the list and the volumes do not exist.
- [x] 11.2 Go through the church region by region with `view` and `section`, close enough to see small things, and write `rebuild/church/parts.toml`: everything the scan shows, repeated things with every place, and what is left out (car, people, poles, signs, scanned trees, the scraps behind the open door). Take the places from the scan's points. Say for each entry how clearly the scan shows it. Leave `reviewed` out.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py -k list` passes. Then go once more through every close view looking only for what is not on the list, and report what this second pass added.
- [x] 11.3 Measure the shared dimensions and write `rebuild/church/volumes.py`: wall lines, heights, roof slopes, zones, and the rough shapes of all five regions. The right tower is measured on its own.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py` passes, and `nix develop --command uv run python -m rebuild build --twice` finds no difference.
- [x] 11.4 Run the checks, compare scan and rough shapes in every pair of pictures and in sections of both, and correct the dimensions. The large walls and roofs should be within about 5 cm; the limits for regions do not apply yet.
  Verify: `nix develop --command uv run python -m rebuild check` succeeds and reports five rough regions and every entry as not built yet. Quote the median of each region.
- [x] 11.5 Add close views to `building.toml` so that every number can be read, make the page, and look at it at 1280 and 390 pixels.
  Verify: `nix develop --command uv run python -m rebuild page` succeeds, every entry is marked in at least one picture, and `sh scripts/project.sh gates` passes. Commit and report, with the entries most in doubt first.

## 12. The user's review (parent session)

- [ ] 12.1 Show the user the page and the Blender file, with the doubtful entries first. The files can also be published as a private artifact.
  Verify: the user has seen `out/church/page/index.html` or its published copy, and their answers are quoted in the session.
- [x] 12.2 Send corrections to `modeller`, and show the user the result again until nothing is missing or wrong.
  Verify: `nix develop --command uv run python -m rebuild page` succeeds after the last correction, and every point of the user is answered.
- [ ] 12.3 Record the day of the user's approval as `reviewed` in `rebuild/church/parts.toml`, and commit it.
  Verify: `git log -1 -p -- rebuild/church/parts.toml` shows the date, and it is a day on which the user approved the list.
- [ ] 12.4 Copy `out/church/` of the worktree to the main checkout, because the worktree is returned after the merge.
  Verify: `diff -rq <worktree>/out/church /home/nixos/lidar-to-3d/out/church` prints nothing.

## 13. Whole-change check

- [ ] 13.1 Go through every scenario of this change's specs and name the test that asserts it. The scenarios of `meta-change-lifecycle` have none: name what happened in this change instead.
  Verify: the report lists each `#### Scenario:` that `grep -rn "#### Scenario" openspec/changes/rebuild-skeleton/specs` prints, with its test.
- [ ] 13.2 Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped, `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, and `git diff --stat af70962 -- src` prints nothing.

## Workflow follow-up

- The archive step updates `arc.md`: status `filling`, the skeleton ticked, the kit and its sitting on the look as the next step.
- `docs/HANDOFF.md` lists the arc as `mapped`. The parent session updates it when the change lands.
