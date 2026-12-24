# HANDOFF — single entrypoint for work-in-flight

**This file owns the live cross-cutting index.** Current posture, cross-arc "next up" sequencing, one line per open arc, and the directory-conventions table. Per-arc working state (checklists, fill status, amendment logs) lives in each effort's own `arc.md` under `docs/arcs/` — never here. Closed arcs and dropped topics go in the sibling ledger `docs/CLOSED.md`, finished changes in `openspec/changes/archive/` — never here. Writes to this file are limited to cross-arc sequencing changes and effort open/close events; a change landing or closing within an already-open effort updates only that arc's `arc.md`. See `docs/arcs/README.md` for the directory-per-effort convention.

## Posture (as of 2026-12-24, `main` with `face-thin-edges`)

lidar-to-3d turns LiDAR scans (PLY point clouds) into textured meshes (OBJ, FBX, glTF). Open3D does the meshing and finds the place of every pixel, xatlas unwraps the mesh, the program writes GLB and OBJ itself, and Blender, run headless, writes FBX and unwraps when xatlas fails. The main line is the `scan-to-model` arc. The `lidar-to-3d` command checks its input, runs the four stages in order and hands files between them. All four are built: a scan of any size becomes two thinned clouds, from them a surface of about 1 million triangles, on it an image with the colours of the scan, and at the end a GLB, FBX or OBJ.

## Next up

Every stage is built and nothing is in flight. The user confirmed the first point; the rest is the proposed order:

1. **Prepare the release script.** `scripts/release.mjs` checks that everything is merged and clean, but setting the version, the list of changes, the commit and the tag are still placeholders.
2. **#12: building the surface crashes now and then on small scans.** About once in several hundred runs. A second try works. It does not hold up the release if it turns out to be hard.
3. **Release 0.1.0.** Before it, the user opens a GLB in the viewer they normally use.
4. **Close `scan-to-model`.** Not confirmed yet. The user decides whether the known problems in its `arc.md` keep it open.

These can wait: #29 (knife-sharp edges and very thin plates), #18 (memory for a street scan), #22 (stripes on an OBJ in F3D), #15 (printed size of tiny scans), #10 (Ctrl-C at the very start). What is known about the crash, and what waits for the user, is in the arc's `arc.md` under "Where work stopped".

## Open arcs

One table row per directory under `docs/arcs/open/`: Arc | Status (exploring, mapped, filling or parked) | link to its `arc.md`.

| Arc | Status | Detail |
| --- | --- | --- |
| `scan-to-model` | filling | [arc.md](arcs/open/scan-to-model/arc.md) |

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
