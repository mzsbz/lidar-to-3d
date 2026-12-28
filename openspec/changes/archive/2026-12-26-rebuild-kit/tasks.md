# Tasks

Baseline at `b2b1822`: `sh scripts/project.sh gates` is fully green, 1,597 passed in 10 min 4 s while other work ran beside it. There are no known failures.

`pytest`, `pyright` and `ruff` below run in the dev shell. "The gates" are `sh scripts/project.sh gates`. "The output folder" is `out/church/` of the worktree. The parent copies the blueprint there before group 1; if it is missing, stop and say so. Everything in `out/` of the main checkout is only read.

**Owners:** groups 1 to 4, 7 and 12 are for `apply`; 5, 8, 9 and 10 for `modeller`; 6 and 11 for the parent session with the user. An owner stops at the end of its groups, commits and reports. One agent works at a time.

**The stop:** after group 5 the user judges the red wall. Until `design-look.md` records that it is accepted, only groups 7 and 8 may go on (design 9).

## 1. Entry 13 and the rules

- [x] 1.1 Test in `tests/test_rebuild_church.py` that entry 13 is *partly seen*, that its note names both leaves, their diamonds and the white, and that `reviewed` is still 2026-12-26. Test in `tests/test_rebuild_assembly.py`, marked `blender`, that a region still builds after an entry was corrected and the day of the review kept.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_church.py` fails because entry 13 is *invented*. The test in Blender passes at once, because it pins what the build does today; it fails while the day is removed from its list.
- [x] 1.2 Correct `seen` and `note` of entry 13 in `rebuild/church/parts.toml` (design 8). Change nothing else in the file.
  Verify: the command of 1.1 passes, and `git diff b2b1822 -- rebuild/church/parts.toml` shows only those two lines.
- [x] 1.3 Write the page with `git show b2b1822:rebuild/church/parts.toml > out/parts-before.toml` as the earlier list, and look at its first step at 390 and 1280 pixels.
  Verify: `nix develop --command uv run python -m rebuild page --since out/parts-before.toml` succeeds, and the page has exactly one card in `Changes`, for entry 13, followed by the approval of the list.
- [x] 1.4 Through the `openspec` skill, extend the design rule on `bpy` in `openspec/config.yaml` to `rebuild/church/kit/`, and add *kit* and *outline* to the vocabulary, one line each. In `.claude/agents/modeller.md` reword the rule on what a script may read, and add `trace`, `outlines`, `samples` and `film` to its table (design 3).
  Verify: `openspec instructions design --change rebuild-kit --json` shows the rule and the words, and `git diff b2b1822 -- .claude` lists only `modeller.md`. The four commands are checked with `--help` in 4.6.

## 2. Outlines as text, and looking at them

- [x] 2.1 Write `tests/test_rebuild_outlines.py` for the format: every key and every refusal of `rebuild-outlines` (unknown kind, two points, an unknown and a left-out entry, a place that the entry does not have, two marks of `seen` in one place, smaller than 3 cm, a crack without a width, a key for a colour), holes, and the distance to an outline, positive inside, compared with a plain calculation. Pin the kinds in `tests/test_vocabularies.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_outlines.py tests/test_vocabularies.py` fails because `rebuild.outlines` does not exist.
- [x] 2.2 Write `rebuild/outlines.py` (design 1 and 2), the path in `building.py`, and `tests/small_house/outlines/` with one wall.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_outlines.py tests/test_vocabularies.py` passes. The distance for 185,000 places and 9,000 edges, about a long wall of the nave, takes under 20 s; quote the time next to the 142 s of design, Context.
- [x] 2.3 Add tests for proposing on generated pictures: a grey band on a red wall whose tone changes slowly, found within 1 cm; a place that is only darker, not proposed; a hole; the way from a pixel to a place and back for all five sides; a recorded file that stays unchanged. For looking: a corner within 2 pixels, and the scan alone beside it.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_outlines.py` fails because nothing can be proposed yet.
- [x] 2.4 Write proposing and drawing, and the commands `trace` and `outlines` (design 4).
  Verify: the command of 2.3 passes. Run `nix develop --command uv run python -m rebuild trace --side right --box 10.4 18.71 2.04 12.4 23.80 6.61` on the church, look at the picture, and say what it found, missed and took for a repair, next to `out/look-sitting/traced.png` of the main checkout.

## 3. Outlines on a wall

- [x] 3.1 Write `tests/test_rebuild_marks.py`, marked `blender`, for the last three requirements of `rebuild-outlines`: the edge within 1 cm on a flat wall and on one that leans and is uneven by 3 cm; no corner moved; faces turned away untouched; one outline over a wall and the band at its foot; a wall without outlines; one part for each place with its entry and mark; a crack that follows the wall; a straight-on picture of a wall in one colour in which the border of a mark cannot be found.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_marks.py` fails because `rebuild.for_blender.marks` does not exist.
- [x] 3.2 Add to `tests/test_rebuild_assembly.py`: a region gets outlines by name; an unknown wall names the region and the walls there are; a damaged file stops the build before the first region and leaves the earlier church; stored values that follow the clock are found and named; an image that a script draws itself is refused.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_assembly.py` fails on all but the last, which pins what the build does today.
- [x] 3.3 Write `for_blender/marks.py` and `site.outlines`, and put a hash of the values stored on each mesh into `church.json` and into `differences` (design 2 and 3).
  Verify: `nix develop --command uv run pytest tests/test_rebuild_marks.py tests/test_rebuild_assembly.py tests/test_rebuild_checks.py` passes.
- [x] 3.4 Reword the rules for region scripts in `rebuild/README.md` as in design 3, and describe the file of outlines and the two commands.
  Verify: `grep -n "loads no files" rebuild/README.md` prints nothing, and each command in the README runs with `--help`.

## 4. Lights, film cameras and samples

- [x] 4.1 Write `tests/test_rebuild_film.py` for `rebuild-film`: the church's six cameras with the values of `design-look.md`, 16 to 9; a building without any; one camera and one light alone. Marked `blender`: the right side brighter than the left and redder than in the overcast light; the grey card within 2 of 255; a comparison picture drawn after a film picture equal to one drawn alone; a picture that is not blank with the GPU hidden. Pin the lights in `tests/test_vocabularies.py`.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py` fails because `building.toml` refuses `[[film]]`.
- [x] 4.2 Write the two lights, the `[[film]]` tables of the church and of the small house, and the command `film` (design 7).
  Verify: the command of 4.1 passes, and `git diff b2b1822 -- rebuild/church/building.toml` only adds `[[film]]` tables.
- [x] 4.3 Build the church with its empty regions and draw the film pictures. Look at all twelve beside `out/look-sitting/sheet-cameras.jpg` of the main checkout.
  Verify: `nix develop --command uv run python -m rebuild build` and then `nix develop --command uv run python -m rebuild film` succeed. The report says what differs from the study, and how long a picture takes.
- [x] 4.4 Write `tests/test_rebuild_samples.py` for the requirements of `rebuild-kit` on samples, with two samples of the test's own. Without Blender: the sheet's width, columns and letters, a copied place beside the scan, no blueprint. Marked `blender`: both lights, one sample alone, the church file unchanged, an image refused, equal twice, and noise with the clock as its seed found.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_samples.py` fails because `rebuild.samples` does not exist.
- [x] 4.5 Write `rebuild/samples.py`, its script for Blender and the command `samples`, and move the checks that both builds need out of `build.py` (design 6). Write `for_blender/nodes.py`, the short notation for nodes. Add `rebuild/church/kit/` with `kit.material` that makes each material once, the list of their names and the list of samples, both still empty. A name joins the list together with its material and its sample. Test that the kit reads no region.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_samples.py tests/test_rebuild_assembly.py tests/test_vocabularies.py` passes.
- [x] 4.6 Describe the kit, `samples` and `film` in `rebuild/README.md`. Run everything so far, commit, and report to the parent that group 5 is for `modeller`.
  Verify: the gates exit 0, `trace`, `outlines`, `samples` and `film` run with `--help`, and `git status --short` is empty.

## 5. The red wall (`modeller`)

- [x] 5.1 Trace the piece of the right nave wall, y 18.71 to 23.80 and z 2.04 to 6.61, into `rebuild/church/outlines/nave-right.toml`: begin with `trace`, then go over the piece in close views and correct, add and leave out by hand. Repairs, areas of another red, stains and cracks. No shadow, glare or leaf. Take the entries from the parts list (212 and 86 among them). Measure the scored lines of the blocks as well; they belong to the wall and not to the outlines.
  Verify: `nix develop --command uv run python -m rebuild outlines rebuild/church/outlines/nave-right.toml` draws them over the scan. The report says for each outline whether it was proposed, corrected or drawn, names every shadow that was left out, and lists what is in doubt with a picture.
- [x] 5.2 Write the recipe for plaster in the kit with its red version and the grey repair mortar, and the sample `red-wall` at its true place. Answer the known faults of the study: repairs that differ in tone, roughness and edge; frayed edges; many tones in the wall over metres and over centimetres; wear that is uneven and has a reason, such as water below a ledge. No repair, stain or crack that the scan does not show.
  Verify: `nix develop --command uv run python -m rebuild samples --only red-wall --twice` finds no difference, and `nix develop --command uv run pytest tests/test_rebuild_samples.py` passes.
- [x] 5.3 Compare the sample with the scan in the overcast light, from the front and from about 2 m, and in the late afternoon light. Name what differs, improve it, and repeat until what is left is small or has a reason. Keep the picture of each round.
  Verify: `nix develop --command uv run python -m rebuild samples --only red-wall` draws the pictures, and the report lists the rounds with what changed and what still differs, first the worst.
- [x] 5.4 Commit and report, with the paths of the pictures for the user: scan and wall side by side, a close one, and the late afternoon.
  Verify: the gates exit 0, and `git status --short` is empty.

## 6. The stop: the user judges the red wall (parent session)

- [x] 6.1 Show the user the pictures of 5.4 and the outlines in doubt, in plain words, and ask whether a large wall may be built like this. Hand group 7 and then group 8 out while waiting, and nothing else.
  Verify: the user has seen the pictures, and their answer is quoted in the session. `git log --oneline b2b1822..` shows no other plaster and no region meanwhile.
- [x] 6.2 If something is wrong, give `modeller` the user's words, let it repeat 5.1 to 5.4 as needed, and show the result again. When the user accepts, add a dated entry with their words to `docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md` and commit it.
  Verify: `git log -1 -p -- docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md` shows the entry, and its day is one on which the user accepted the wall.

## 7. Shapes (may go on during the stop)

- [x] 7.1 Write `tests/test_rebuild_shapes.py`: a profile along an open and a closed path, with mitred corners of 90 and 135 degrees; a tube along a bent path; both closed, facing outwards, to measure within 1 mm; a path that turns back on itself and a tube too thick for its bend refused by name.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_shapes.py` fails because `rebuild.shapes` does not exist.
- [x] 7.2 Write `rebuild/shapes.py` with NumPy alone, as `Shape` of `volumes.py`.
  Verify: the command of 7.1 passes, and so does `nix develop --command pyright`.
- [x] 7.3 Let `marks.put` cut long, narrow faces without splinters. A face of 5.09 m by 10 cm gave 3,139,162 triangles on the slab of the red wall, and faces of 10 cm by 10 cm gave 438,598. Begin with a test that fails on such a face. Afterwards the number of triangles depends little on how the wall was divided before, the solid stays closed, and the edges of the marks are as fine as the cell asks. Correct the advice in `rebuild/README.md` to build such walls from squares.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_marks.py` fails before the fix and passes after it. `nix develop --command uv run python -m rebuild samples --only red-wall --twice` finds no difference, and its pictures show the same wall as before.
- [x] 7.4 Bring the spec `rebuild-film` and its tests together. Find out whether a comparison picture can equal the one drawn alone exactly, and make the test exact or let the scenario and design 7 say what is checked and why. Compare the limits of the grey card, of the redness and of the picture without a GPU with the spec as well.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_film.py` and `openspec validate rebuild-kit --strict` pass, and `sh scripts/project.sh gates` exits 0. Commit and report that group 8 is for `modeller`.

## 8. Builders, and materials that are no plaster (`modeller`, may go on during the stop)

- [x] 8.1 Write `tests/test_rebuild_kit.py`, marked `blender` where it builds: each of the six builders to measure within 1 cm, facing outwards, with a material on every part; both runs of a moulding in one mitre; an impossible size refused by name; two callers share one material; every material and every builder has a sample.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py` fails because the builders do not exist.
- [x] 8.2 Write the materials of design 5 except the plasters, each with a sample beside the place in the scan that its colour comes from: cement, sandstone, roof tile, painted wood and metal, bare metal, bronze, clear and coloured glass, asphalt, earth, grass. Write down the place for each.
  Verify: `nix develop --command uv run python -m rebuild samples --twice` finds no difference. Look at each in both lights and say what is weak.
- [x] 8.3 Write window, round window and balcony, measured on the front and the nave with `view` and `section`. Samples: a front window with its balcony, a nave window, a lower window of the rear wing, a round one of a tower.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py -k "window or balcony"` passes. Look at each sample beside the scan and name what differs.
- [x] 8.4 Write door, moulding and tiled roof. Samples: a side door, one leaf of the main door after the table in `design-look.md`, a cornice around a corner, a piece of roof with ridge and mortar.
  Verify: `nix develop --command uv run pytest tests/test_rebuild_kit.py` passes. Look at each sample beside the scan and name what differs.
- [x] 8.5 Describe the builders in `rebuild/README.md`, with one example. Commit and report.
  Verify: the example runs as a region of the small house in a throwaway copy with `nix develop --command uv run python -m rebuild build --building <copy>`, and `git status --short` is empty.

## 9. White, blue and cream plaster (`modeller`, only after the user accepted the red wall)

- [x] 9.1 Check that `design-look.md` records the user's acceptance, and stop if it does not. Then make white, blue and cream from the accepted recipe, with less wear where the front is freshly painted. Samples: each colour, and white and blue meeting at a painted border with a ledge above.
  Verify: `nix develop --command uv run python -m rebuild samples --twice` finds no difference, and `nix develop --command uv run pytest tests/test_rebuild_kit.py` passes in full.
- [x] 9.2 Add a sample with one mark of each kind, *repair*, *faded*, *stain*, *writing* and *crack*, on red and on white, from outlines made for the sample and marked *invented*. Put plaster into the samples of group 8 that used plain white.
  Verify: `nix develop --command uv run python -m rebuild samples` draws them. Look at each kind in both lights and say what is weak.

## 10. The sheet (`modeller`)

- [x] 10.1 Draw all samples and the sheet. Look at the sheet at its full size and at 390 pixels, and put first what matters most: the red wall, the plasters, windows and doors.
  Verify: `nix develop --command uv run python -m rebuild samples` writes the sheet, every material and every builder is on it in both lights, and every name can be read at 390 pixels.
- [x] 10.2 Run everything, commit and report: what is good, what is weak, what was invented, and the questions for the user.
  Verify: the gates exit 0, `nix develop --command uv run python -m rebuild build --twice` finds no difference, `nix develop --command uv run python -m rebuild check` ends with 0, and `git status --short` is empty.

## 11. The user judges the kit (parent session)

- [x] 11.1 Show the user the sheet, and the page of 1.3 with the one changed entry. Send corrections to `modeller` and show the result again until the user is content.
  Verify: the user's answers are quoted in the session, every point is answered, and `nix develop --command uv run python -m rebuild samples --twice` finds no difference after the last correction.
- [x] 11.2 When the user has approved the changed list, set `reviewed` to that day, and commit it. Without an approval leave the day as it is and say so in the pull request.
  Verify: `git diff b2b1822 -- rebuild/church/parts.toml` shows entry 13 and, if it was approved, the day of the approval, and nothing else.
- [x] 11.3 Copy `samples/`, `film/` and `outlines/` of the output folder to `out/church/` of the main checkout, because the worktree is returned after the merge.
  Verify: `diff -rq` of each of the three folders in both places prints nothing.

## 12. Whole-change check

- [x] 12.1 Go through every scenario of this change's specs and name the test that asserts it.
  Verify: the report lists each line that `grep -rn "#### Scenario" openspec/changes/rebuild-kit/specs` prints, with its test.
- [x] 12.2 If 11.2 changed the day of the review, adapt the test of 1.1 to it. Run the full local gates and the CI variant after everything is committed.
  Verify: `sh scripts/project.sh gates` exits 0 with no test skipped, `env -u IN_NIX_SHELL sh scripts/project.sh gates --ci` exits 0, and `git diff --stat b2b1822 -- src pyproject.toml uv.lock` prints nothing.

## Workflow follow-up

- The archive step ticks the kit in `docs/arcs/closed/2026-12-29-agent-rebuild/arc.md` and makes the front the next step. The map does not change, so `amendments` stays 0.
- For the front: its entries 3, 5 and 28 are marks, and its two leaves of the main door come from the kit's door.
