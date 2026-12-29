# HANDOFF — single entrypoint for work-in-flight

**This file owns the live cross-cutting index.** Current posture, cross-arc "next up" sequencing, one line per open arc, and the directory-conventions table. Per-arc working state (checklists, fill status, amendment logs) lives in each effort's own `arc.md` under `docs/arcs/` — never here. Closed arcs and dropped topics go in the sibling ledger `docs/CLOSED.md`, finished changes in `openspec/changes/archive/` — never here. Writes to this file are limited to cross-arc sequencing changes and effort open/close events; a change landing or closing within an already-open effort updates only that arc's `arc.md`. See `docs/arcs/README.md` for the directory-per-effort convention.

## Posture (as of 2026-12-24, release 0.1.0)

lidar-to-3d turns LiDAR scans (PLY point clouds) into textured meshes (OBJ, FBX, glTF). Open3D does the meshing and finds the place of every pixel, xatlas unwraps the mesh, the program writes GLB and OBJ itself, and Blender, run headless, writes FBX and unwraps when xatlas fails. How the parts fit together is in [scan-to-model.md](architecture/scan-to-model.md). The `lidar-to-3d` command checks its input, runs the four stages in order and hands files between them. All four are built: a scan of any size becomes two thinned clouds, from them a surface of about 1 million triangles, on it an image with the colours of the scan, and at the end a GLB, FBX or OBJ.

## Next up

**This is the branch `rebuild`.** It holds the finished rebuild of the church, an experiment that is not on `main`. Nothing is planned for it. Its open problems are the issues with the label `rebuild`, and its structure is in [church-rebuild.md](architecture/church-rebuild.md).

- **A change to the rebuild** is cut from `rebuild` and its pull request goes to `rebuild`. `node scripts/change.mjs` knows only `main`, so lease the worktree with `treehouse get --lease --base rebuild -b change/<name>` and open the pull request with `gh pr create --base rebuild`.
- **A change to the program** goes to `main` first. Then merge `main` into `rebuild` as usual. The commit that took the rebuild out of `main` (cf9ee89) is merged here already, with `git merge -s ours`, so that its deletions do not come along. Still look at the merge before you push it: nothing in `rebuild/` may be gone. The other way round, `rebuild` is not merged into `main`.

Work on the program itself stopped on 2026-12-24 with release 0.1.0, and none of the issues below has been started. Proposed order, not confirmed by the user:

1. **#18: reading a street scan needs 6 GB of memory.** Too much for a computer with 8 GB. The cause is not known. First step: find it, then show the user the options before changing anything. The issue has the measurements and a guess, that a piece of a binary file holds several times as many points as one of an ASCII file.
2. **#38: Blender leaves almost the whole colour image empty on a long scan.** Measured on generated strips: 1 % filled where xatlas fills 56 %. It only matters when xatlas fails, which was not seen on a real scan.
3. **#15 and #10:** the printed size of tiny scans, and Ctrl-C at the very start. Both look small.
4. **The rest can wait until someone meets it:** #22 (stripes on an OBJ in F3D), #29 (knife-sharp edges and very thin plates), #37 (small, perfectly flat strips), #39 (spots of one colour on sparse scans) and #40 (colours that mix in a small image).

A new release is due when something changes that users notice, with `/release`. Known limits without an issue are in the [record of the closed arc](arcs/closed/2026-12-24-scan-to-model/arc.md) under "Known problems".

## Open arcs

One table row per directory under `docs/arcs/open/`: Arc | Status (exploring, mapped, filling or parked) | link to its `arc.md`.

None at the moment.

## Directory conventions

| Path | What lives there |
| --- | --- |
| `docs/HANDOFF.md` | This file — the live cross-cutting index only (posture, next up, open-arc links) |
| `docs/CLOSED.md` | Closed arcs and dropped topics — one dated bullet each, newest first, append-only; not loaded by default, no size budget |
| `docs/arcs/open/<name>/` | One directory per open effort: `arc.md` (status + working state), `map.md` (pinned map, mapped arcs), `design-<system>.md` (one system's rules), `exploration.md` (pre-map thinking). See `docs/arcs/README.md`. |
| `docs/arcs/closed/<date>-<name>/` | Closed efforts, same shape, kept as records; links here stay valid |
| `docs/architecture/` | Durable normative docs with no arc lifetime (system models, doctrines, conventions, lessons) — maps graduate here when their arc closes |
| `docs/reports/` | Immutable reference artifacts: reviews, comparisons, measurement output — nothing normative, nothing arc-scoped |
| `docs/reports/weekly/` | Generated weekly hygiene + change reports and `metrics.jsonl` (append-only) |
| `openspec/deferred/` | Parked/deferred scopes, each with a matching GitHub backlog issue; tracked there, NOT in this file's open items |
