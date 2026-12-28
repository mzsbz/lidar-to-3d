# Design

## Context

Regions of [the map](../../../../docs/architecture/church-rebuild.md): blueprint, volumes, assembly, checks, and the boundary of the five building regions. The rules come from [design-blueprint-and-checks.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-blueprint-and-checks.md). This document settles how the code does it.

The trial's tools are in `out/tower-test/tools/` and `out/church-plan/` of the main checkout. They are throwaway scripts for one tower: read them, do not copy them.

Tried on 2026-12-25 while planning, on this machine (16 threads, 15 GB):

| What | Result |
| --- | --- |
| Sort all 177,481,850 points of the scan into cubes of 2 m, with `ply` and `workers.pool` | 37 s, a file of 2.7 GB, 2,750 cubes, the largest with 1.4 million points |
| Nearest surface for 7.4 million points on a model of 1 million triangles, Open3D on the processor | under 1 s |
| Direction of the front, from the walls of today's model | 44.327 degrees in the scan. The four wall directions differ from it by up to 0.08 degrees, so the church is not exactly square |
| Middle between the outer sides of the towers, front wall, forecourt at the foot of the steps, in the turned scan | x = -2.115, y = -15.30, z = -52.137 |
| Rule for thin surfaces on the towers of the trial | see decision 8 |

With that frame the church is 23.5 m wide over the towers and 47.6 m deep. The side walls of the nave are at x = ±10.85, its back wall at y = 32.1, the ridges at 16.3 and 13.9 m, and the tower tops at 27.36 (left) and 27.12 m (right). These numbers are for comparison, not to be copied.

## Goals / Non-Goals

**Goals:**

- A later change builds a region by editing that region's script, and adds to the kit or the volumes what it shares.
- Everything except Blender itself is tested in CI, on a small generated house.
- Whoever models can look at and measure any place without writing a tool first.

**Non-Goals:**

- The kit, materials, light and the final cameras: the sitting on the look.
- A tool for any building. The code takes the building's folder as an argument, because the tests need a second one, but only the church has to work.
- Changing the limits of the checks. They are looked at again after the front is built.

## Decisions

### 1. Folders and commands

```
rebuild/
  __main__.py      python -m rebuild frame | blueprint | view | section | build | check | page
  building.py      reads a building's folder
  frame.py         the frame: measure, record, move points into it
  points.py        the scan's points sorted by place
  surface.py       the scan's mesh in the frame, and cutting any mesh
  drawings.py      sections, and finding the pixel of a place in a view
  blueprint.py     makes the blueprint and its stamp
  parts.py         the parts list and the reasons
  assembly.py      starts the build, reads its result, compares two
  checks.py        parts list and distance      thin.py   thin surfaces
  page.py          the review page, with page.css and page.js
  for_blender/     scripts that run inside Blender: build.py, scan_file.py, pictures.py
  church/
    building.toml  title, credit, scan, frame, cameras, views
    parts.toml     the parts list
    reasons.toml   written reasons for failures
    volumes.py     shared dimensions, zones and rough shapes
    regions/       front.py, towers.py, nave.py, rear_wing.py, surroundings.py
```

Results go to `out/church/`, or to the folder given with `--out`. `blueprint` takes the scan and today's model with `--scan` and `--model`, because both exist only in the main checkout.

- **TOML** for what people and agents edit by hand: Python reads it without a package, and it allows comments and small diffs. JSON has no comments, and a Markdown table cannot hold boxes.
- **`volumes.py` is plain Python with NumPy**, without `bpy`. So CI can test the dimensions, the checks can read the zones, and Blender can build from the same file.
- **`trimesh`** (already in `dev`) reads today's GLB. **Pillow** joins the `dev` group for lines, numbers and JPEGs. Writing sections as SVG would need no package, but an agent cannot look at an SVG. Neither package reaches the installed program.
- Blender runs only through `lidar_to_3d.blender.run_script`. The scripts in `for_blender/` put the repository's folder on their own path, so that they can import `volumes.py` and the regions.

### 2. The frame is measured once and then a record

`frame` measures four things on today's model and on the scan's points:

| Value | How |
| --- | --- |
| Angle | The direction in which most wall area faces, modulo 90 degrees, refined on walls within 0.3 degrees. The front is the side where the highest points are |
| x = 0 | The middle between the outer sides of the towers |
| y = 0 | The front wall between the towers |
| z = 0 | The forecourt at the foot of the steps, median of the points in a strip in front of the lowest step |

`building.toml` says in which boxes to look for the last three. `frame --write` records the angle and the position, together with the scan's number of points and size in bytes. From then on the numbers in the file are the frame. Without `--write` the command only reports the difference, since a small shift would silently move every place in the parts list.

z = 0 is the forecourt and not the platform, as the user decided. The trial's tower stood at the same height: its rod ended at 27.4 m, and here it ends at 27.36 m.

The frame is upright although the left tower leans by about 1.5 cm per metre. A lean belongs to the region that builds it.

### 3. All points, sorted by place, on disk

`points.py` reads the scan in the pieces that `ply.cut` gives, in `workers.pool`. Each process moves its piece into the frame, sorts it by cubes of 2 m and writes it. The main process then joins the parts of each cube into `points.bin` (three 32-bit floats and three bytes per point) with an index. A box is read by mapping the file and taking the cubes that it touches.

- The cubes start at multiples of 2 m, so that no 20 cm square is divided between two.
- Checks go cube by cube and add up counts, so their memory does not grow with the scan.
- A box from the scan itself would cost 30 s each time, and one file per region would tie the blueprint to the regions.

### 4. Views and sections

- **Views** are drawn by Blender from today's model: once with its colours and no light, once in grey with a fixed sun. Blender also draws the rebuild, so one renderer serves both sides of a comparison. Cycles uses CUDA when it is there and otherwise the processor. OptiX is never asked for: on this machine it fell back to the processor.
- **A view's camera is plain data** (side, box, pixels per metre), so the pixel of a place is a calculation that CI can test.
- **Sections** are cut from the mesh with NumPy and drawn with Pillow: the scan's surface in black, its points within 5 mm of the cut in their own colours, and on request the rebuild in red. The points matter where the scan is thin, since the surface there is a guess.
- **The standard set** is five whole sides, a close view of each region's sides, and level and upright sections through each region. `view` and `section` draw any other box.
- `scan.blend` holds the scan's mesh with its colours, in the frame, for looking at beside the rebuild.

A `stamp.json` records frame, scan and model. A command that finds another frame in it refuses.

### 5. The parts list

```toml
reviewed = 2026-12-27          # the day the user reviewed it; absent until then
retired = []                   # numbers of removed entries

[[part]]
number = 12
name = "Lightning conductor, left tower"
region = "towers"
action = "build"               # or "leave out"
seen = "partly seen"           # or "seen", "invented"
places = [[-9.9, 3.1, 12.0, -9.8, 3.2, 26.0]]   # x, y, z from, x, y, z to
note = "On the back of the belfry"
within = 0.10                  # optional, metres
```

- The count is the number of places, so the two cannot contradict each other.
- The regions and the words for `action` and `seen` are defined once, in code, and pinned in `tests/test_vocabularies.py`.
- The date makes the user's rule, nothing in detail before the review, something the build can check. Correcting the list later does not remove it.
- A left-out thing may have several boxes. They should keep a few centimetres away from walls, because every point in them is ignored by the distance checks.

### 6. The build and its contract with a region

```python
def build(site: Site) -> None: ...
```

`Site` gives a region the volumes and `site.add(object, name, entry=…, seen=…, parent=…)`. A region builds its objects as it likes and hands each over. `build.py` starts from an empty Blender file, calls the five regions in the map's order, and adds the rough shapes of each region that handed over nothing. It then checks names, marks, images and links, and saves next to the target, to be renamed when complete.

- An entry's number stands on the topmost object of a thing; everything below inherits it. A window of 30 objects is one thing.
- The build also writes `church.npz` and `church.json`: every triangle after modifiers, with its part, and every part with its parent and marks. The checks read these and need no Blender, so CI can test them on generated ones.
- The five region scripts of the church are there and empty. There is no kit yet: an empty module would promise a shape that the sitting on the look has not settled.

*Alternative:* no rough shapes in the file once regions exist. But then a region could not be seen next to its neighbours, and points near a border would be far from everything.

### 7. An equal second build

`build --twice` builds a second time into a temporary folder and compares names, parents, marks, triangles as stored bits, and for each material its nodes, their values and links. It names the first parts that differ. The `.blend` files themselves are not compared, because they hold addresses and times.

Blender seeds some noise from the clock when no seed is given. The comparison finds that; the contract in `rebuild/README.md` tells region authors to set every seed.

### 8. The checks

**Which points count.** `volumes.py` gives each region a zone of boxes. Zones do not overlap. A point belongs to the zone that holds it, and to none if it is in a left-out entry's box. The zones do not depend on what was built, so a missing wall counts against its region. The distance goes to the nearest surface of the whole church, so a border costs nothing.

**Thin surfaces.** The design document says what to measure; three ways of doing it were tried on the two towers of the trial with 7.4 million points. Run 3 has the wrong ledge.

| Way | Thin squares off on the ledge, run 2 (good) | Run 3 (wrong) |
| --- | --- | --- |
| Each point counts for the surface nearest to it, measured along the main axis | 45 of 235 | 54 of 181 |
| Squares taken from today's scan surface instead of the rebuild | 64 of 194 | 104 of 194 |
| **As below** | **15 of 112** | **87 of 165; on the part `cornice/weathering` alone 83 of 90** |

The first two miss the fault, because a point under a ledge that is too high is nearest to the wall behind. So:

1. A point within 2 cm of a surface is explained, and counts for the square it is nearest to.
2. Any other point looks 20 cm along each axis, both ways. It counts, with its distance along the surface's normal, for every surface it meets that mainly faces along that axis.
3. A square is off when more than half of its points are more than 3 cm away. That needs two counters per square and no sorting.
4. The thin squares of one entry that face the same way are one surface.

**Surfaces that touch.** Where a ledge meets a wall, two surfaces are equally near to a point. Open3D then names whichever its search meets first, and that depends on the processor: of the same surface one machine found 0 of 39 squares off and the runner of CI 24 of 45. So Open3D only finds what is near. The tool measures the distances itself, in double precision, and says which surface counts: along an axis the one that is turned towards the point, and otherwise the one with the lowest entry, then the first by name and direction. The order of the parts in the file does not count. A square begins 0.02 mm before a multiple of 20 cm, because edges like to be exactly there. On the church the check takes about a minute longer, 425 s instead of 369.

**This will list more than real faults.** On run 2, the good tower, 25 of 116 thin surfaces with 5 or more squares still fail, and 79 of 382 in all. Not examined is how many of them are real mistakes. Grouped by entry instead of by part there will be fewer, and boxes for left-out things were missing in the trial. The user therefore decided on 2026-12-25 that only thin surfaces of five squares or more need a fix or a reason; the design document has the dated entry. The smaller ones are measured in the same way and listed as *small*. They never make `check` fail and cannot have a reason. The report sorts thin surfaces by size and shows for each how many squares are off.

**Place in the parts list.** The middle within 10 cm along each axis, and each side's length within 10 cm or 10 %, whichever is more. `within` on an entry replaces the 10 cm in both. The reasons are in the design document.

**Pictures.** Eight cameras to begin with: five sides, two from the air, one from the street. The scan is shown in its own colours without light, the rebuild in soft, neutral light, and both in grey. The sitting on the look replaces cameras and light. The scan's pictures are kept until a camera changes.

**Reasons** in `reasons.toml` name a check and an entry, a region or a thin surface, and a sentence. `check` writes `checks.json`, prints a summary and ends with 1 when a failure in a built region has no reason, small thin surfaces aside.

### 9. The page

`index.html` with its style and script inside and `pictures/` beside it. Style and script are written in `page.css` and `page.js`, without a library. Numbers are links laid over a picture at a percentage of its size, so they stay sharp, can be tapped, and need no script to jump to the entry. Where two would cover each other they are moved apart, with a line to the place. A ray against the scan's surface decides whether a place is hidden in a view.

**Questions first.** Whoever makes the list is sometimes unsure what a thing is, or whether to build it. Such an entry gets a `question` in `parts.toml`: one plain question that ends with the recommendation. The page opens with the step `Decide`, with one card for each: number, name, question, what the list says now, and a close picture cut from the scan. The answer is the entry's `action`; once it is settled the `question` is deleted. Without a question there is no such step.

- **The picture** shows the place with a thin frame and at least 2.5 m of its surroundings, or three times its size. An entry with several places shows the one that is seen best, frames whichever others are in the picture, and says how many there are.
- **The side** is the one from which the place looks largest and is covered least, measured with rays against the scan's surface. Where something is in front of it, the picture starts just before the place, so a bell is seen from inside its chamber. The list can say `question_side` and `question_box` when that choice is poor.
- The frame is drawn over the picture by the page, so the picture itself stays as it is.

**Few numbers on whole sides.** With 209 entries a picture of a whole side carried up to 236 numbers, joined to their things by long crossing lines, and nobody could read it. So a view in `building.toml` can say which `region` it shows closely. A place gets its number in the close views that show it. A view without a region shows the whole building, and carries only the numbers of places that no close view shows. The step of a region shows its close views, and after them each whole side that carries a number of this region. A whole side without a number is left out, because `Compare` shows the same side.

**One step at a time.** The first page was one document, about 90,000 pixels tall on a computer and 136,000 on a phone, and the user could not find their way in it. So the script shows one step and hides the others. The document stays the same: without script everything is visible, one below the other, and the script takes names and notes from the same table instead of a second copy. The address names the step or the thing (`#towers`, `#question-70`, `#entry-12`). A new step is a new place in the browser's history. The next question or picture within a step replaces the present one, so the back button leaves a step at once.

- **Decide** fills the screen: the picture takes whatever height the text and the buttons leave.
- **A region** is a row of pictures that the browser itself lets one swipe (`scroll-snap`). The buttons are in a bar at the bottom of the screen. The numbers are arranged twice when the page is written, for a picture of 360 by 420 pixels and for the enlarged one, so that they cover each other in neither. On the small one a number that would end up more than 40 pixels from its place is a dot on it instead, because long crossing lines hid the picture; every entry gets its first number before any gets a second one. A tap near a number counts, because the small numbers are smaller than a finger.
- **An entry** opens in a panel at the bottom, and the page scrolls until its number is visible above it.

**Answers are kept in the browser, or in the private artifact.** Every answer goes to `localStorage` at once. In an artifact there is also a database, which can take a minute to say that it is there, or that it is not. The page works from the start and joins the two when the database has answered.

- One document for each answer in the collection `answers`, with the ids `question-70`, `entry-12` and `region-towers`. Fields: `kind` (`question`, `entry`, `region`), `number` or `region`, `name`, `choice` (`recommended`, `other`, `right`, `wrong`, `complete`, `missing`), `text`, `at` (ISO time) and `list`, the first eight digits of the SHA-256 of `parts.toml`. An answer to an earlier list that the page does not know still counts, and the page says that it is one.
- The newer answer wins by `at`. A changed answer always gets a later time than the one it replaces, even when the clocks of two devices differ.
- Nothing is written before the database has answered itself. A snapshot from its cache can be older than what another device saved.
- An answer that is taken back is deleted in the database and remembered in the browser as taken back, so that an old copy does not bring it back. An answer that the browser holds and the database does not is written again, never dropped: an answer that comes back is a nuisance, and a lost one is worse. It is dropped only when the page sees it disappear while it is open.
- One write at a time for each document. A failed one is tried again after 2 seconds, then after twice as long each time, up to a minute.

**Only what changed.** After a correction the user should not go through the whole list again. `page --since FILE` takes the parts list that they answered, compares it entry by entry with the present one, and puts the step `Changes` first. The command knows nothing of Git; the file comes from `git show <commit>:rebuild/church/parts.toml`. Cards, buttons and order work like `Decide`. A change of the tolerance `within` is no card, because it says nothing about the church.

- **Why the earlier list and not only a hash of each entry:** the answers that exist hold only the version of the whole old list. With the old file the page knows that version and which entries differ from it, and it can also show what the list said before.
- **Which answers count.** One to the present list counts. One to the earlier list counts unless its own entry changed; for a question its text decides, for a region all its entries. One to any other list counts with a remark, unless the entry changed after the earlier list. An approval counts for its own version only.
- **Nothing old is overwritten.** The old answer to a changed entry stays in `entry-12`. The new one goes to `entry-12-<version>`, with the first eight digits of a hash of the entry's content; the same holds for questions and regions. The id does not depend on what the database has already said, so it is right also before the database answers. An entry that did not change or is new keeps the plain id. The fields are the same as before.
- **The approval** is the document `approval` with the kind `approval` and the choices `approved` and `not-yet`. When it was given for another version, the new one goes to `approval-<version of the list>`.
- **A region gets its tick back** once every change in it is judged. Otherwise the user would have to go through all pictures of a region again because of one corrected note.
- **Not known to the command:** what the user answered. So it cannot put first what contradicts an answer. Last come entries that had a question and changed in nothing but their note.

The page holds no address except the credit's links. Publishing is done by Claude in a session, from the same folder. The limits of an artifact (256 files, 32 MiB each, 64 MiB in all) are checked when the page is written, because by then the pictures can still be made smaller.

### 10. Who does what

The tools have right and wrong answers, so `apply` builds them. The parts list, the cameras' framing and the volumes need someone who looks at the church and judges what a thing is; in the trial, the one run at `medium` left out a conductor without saying so. So the new `modeller` does them:

| Groups in `tasks.md` | Owner |
| --- | --- |
| 1 to 10 | `apply` |
| 11 | `modeller` |
| 12 | the parent session, with the user |
| 13 | `apply` |

**Handing over.** `apply` commits, reports and stays warm. The parent needs `modeller` as a type of agent, but its definition is only on this branch, and a session reads the definitions of the folder in which it was started. According to [Claude Code's documentation](https://code.claude.com/docs/en/sub-agents), read on 2026-12-25 and not tried, `/add-dir <worktree>` also loads that folder's agents. So the user types that, or starts a new session with `claude --add-dir <worktree>`. The parent looks whether `modeller` is now offered, and that `CLAUDE_CODE_EFFORT_LEVEL` is not set, because it would override the definition. If it is not offered, the parent asks the user. An unspecific agent in its place would run at the session's effort without anyone noticing.

The parent gives `modeller` the change, the worktree and the group. Later changes of the arc work the same way, with the definition on `main`.

**`.claude/agents/apply.md` and `.claude/commands/opsx/` stay as they are.** They are synced from the harness, and a local edit would be lost. The rule stands in `CLAUDE.md`, which every agent reads.

### 11. Where large files end up

During the change everything is in `out/church/` of the worktree. The worktree is returned after the merge, so the parent moves the folder to the main checkout before that (task 12.4). Later changes give that folder with `--out` or make the blueprint again, which takes minutes.

### 12. Tests

`tests/small_house/` is a second building: a house with a ledge, two bells, a conductor and a tree, two regions and its own list. `tests/rebuild_scene.py` generates its scan (turned by 44.3 degrees, thin on the ledge), its surface as a GLB, and builds with one fault each.

| What | Marker |
| --- | --- |
| Frame, points, sections, pixel of a place, stamp | none |
| Parts list, reasons, zones, volumes, imports between regions | none |
| All of `checks.py` and `thin.py`, on generated `church.npz` files | none |
| The page: links, limits, credit, numbers | none |
| The page in a browser: steps, answers, a false database, sizes on a phone | none |
| The church's own list and volumes: valid and closed, without the scan | none |
| Build, equal second build, refusals inside Blender, views and pictures | `blender` |

The tests of the page in a browser use the Chromium of nixpkgs, headless, in both dev shells, driven by Playwright. A page that keeps answers can lose them, and only a browser shows that. Playwright brings its own Node, which does not start on NixOS, so the dev shell gives it the one of nixpkgs. Selenium was not taken because it needs a second program that has to fit the browser's version; a client of our own for Chromium's protocol would have to be maintained.

The runs on the real church are not tests, since CI has neither scan nor Blender. Their results are quoted in the report.

## Risks / Trade-offs

- [The thin-surface rule reports many failures on good work] → Only those of five squares or more need a reason, and the report sorts by size. The user looks at the limits again after the front.
- [The list is long and still misses something] → The list is made from close views of each region, not from the whole sides, and the user looks for what is missing.
- [A box around a tree also hides the wall behind it] → Several small boxes. The page shows left-out things with their boxes' numbers.
- [The change is large] → Decided with the user on 2026-12-25: it stays one change. The tools (groups 1 to 10) and the church's content (group 11) are separate commits, so they can be reviewed one after the other. The arc asks for one skeleton, and the real church shows whether the tools work.
- [`/add-dir` does not load the definition] → A new session, then the user.
- [Rendering without a GPU is slow] → Only pictures and views need it, and each can be drawn alone.
