# HANDOFF — single entrypoint for work-in-flight

**This file owns the live cross-cutting index.** Current posture, cross-arc "next up" sequencing, one line per open arc, and the directory-conventions table. Per-arc working state (checklists, fill status, amendment logs) lives in each effort's own `arc.md` under `docs/arcs/` — never here. Closed arcs and dropped topics go in the sibling ledger `docs/CLOSED.md`, finished changes in `openspec/changes/archive/` — never here. Writes to this file are limited to cross-arc sequencing changes and effort open/close events; a change landing or closing within an already-open effort updates only that arc's `arc.md`. See `docs/arcs/README.md` for the directory-per-effort convention.

## Posture (as of 2026-12-23, `main` with `mesh-surface`)

lidar-to-3d turns LiDAR scans (PLY point clouds) into textured meshes (OBJ, FBX, glTF). Open3D does the meshing, and Blender, run headless, does the texture baking. The main line is the `scan-to-model` arc. The `lidar-to-3d` command checks its input, runs the four stages in order and hands files between them. Ingest and meshing are built: a scan of any size becomes two thinned clouds, and from them a surface of about 1 million triangles. Texturing and export are not built yet, so the command writes no model.

## Next up

1. **`scan-to-model` texturing**: put the colours of the scan on the surface. Blocking input: its design sitting with the user.
2. **`scan-to-model` export**: write GLB, FBX and OBJ. It can move forward, since it needs only the skeleton. It needs its design sitting first.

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
