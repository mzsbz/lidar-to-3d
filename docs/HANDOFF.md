# HANDOFF — single entrypoint for work-in-flight

**This file owns the live cross-cutting index.** Current posture, cross-arc "next up" sequencing, one line per open arc, and the directory-conventions table. Per-arc working state (checklists, fill status, amendment logs) lives in each effort's own `arc.md` under `docs/arcs/` — never here. Closed arcs and dropped topics go in the sibling ledger `docs/CLOSED.md`, finished changes in `openspec/changes/archive/` — never here. Writes to this file are limited to cross-arc sequencing changes and effort open/close events; a change landing or closing within an already-open effort updates only that arc's `arc.md`. See `docs/arcs/README.md` for the directory-per-effort convention.

## Posture (as of 2026-12-22, `main` at project setup)

lidar-to-3d turns LiDAR scans (PLY point clouds) into textured meshes (OBJ, glTF). Open3D does the meshing, and Blender, run headless, does the texture baking. The toolchain, checks and CI are set up. The only product code is a PLY loader; nothing is in flight.

## Next up

1. **Mesh a scan** (unscheduled): a command that reads a PLY and writes an untextured mesh with Open3D. Blocking input: a real sample scan, to choose the reconstruction method and its settings.
2. **Bake the texture** (unscheduled): UV-unwrap the mesh and bake the scan's colours into an image with Blender. Blocked by 1.
3. **Export the model** (unscheduled): textured OBJ and glTF. Blocked by 2.

## Open arcs

None. One table row per directory under `docs/arcs/open/`: Arc | Status (exploring, mapped, filling or parked) | link to its `arc.md`.

| Arc | Status | Detail |
| --- | --- | --- |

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
