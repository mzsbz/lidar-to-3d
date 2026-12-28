# Proposal

Tracking issue: #49

## Why

The tower test showed that an agent can rebuild a part of the church well when it has a full blueprint, a list of small things and checks that catch mistakes. All of that was made by hand for one tower and lies outside git. The arc `agent-rebuild` needs it for the whole church before anything is modelled in detail.

## What Changes

This is step 1 of [the map](../../../../docs/architecture/church-rebuild.md). It touches the regions blueprint, volumes, assembly and checks, and the boundary of every building region. It is built from [design-blueprint-and-checks.md](../../../../docs/arcs/closed/2026-12-29-agent-rebuild/design-blueprint-and-checks.md).

- **A folder `rebuild/`** next to `src/`, outside the installed package, run with `python -m rebuild`.
- **The church frame**, measured once and recorded in git. Everything else uses it.
- **The blueprint** of the whole church, made by one command: every point of the scan sorted by place, the scan's mesh in the church frame, straight-on views and sections. Further views and sections of any place can be drawn on request.
- **The parts list** of the whole church, in git. The user reviews it before any detailed modelling, and the build enforces that.
- **The volumes**: rough shapes of the whole church and the dimensions where regions meet, in git.
- **An assembly** that builds the church file from nothing with one command. All five regions are empty, so it shows the rough shapes. A second build can be compared with the first.
- **Four checks**: parts list, distance, thinly scanned surfaces, and pictures from fixed cameras. What fails is fixed or gets a written reason once a region is built. Thin surfaces of fewer than five squares are only listed.
- **A review page** that opens from disk, offline and on a phone, one step at a time, and keeps the user's answers in the browser or in the private artifact.
- **An agent definition for modelling**, `modeller` (Opus-class, `xhigh`), and the routing in `CLAUDE.md`.
- **Lint, types and tests cover `rebuild/`** in the local gates and in CI.
- **An area `rebuild`** for findings, in `.raise.json`.

The installed package and the `lidar-to-3d` command do not change. No kit, no materials and no detailed part is built.

## Capabilities

### New Capabilities

- `rebuild-blueprint`: the church frame, and what can be read, seen and measured of the scan in it.
- `rebuild-parts-list`: what the list of all things holds, how it stays valid, and the user's review before modelling.
- `rebuild-assembly`: how the church file is built from scripts, what a region may do, and that a second build is equal.
- `rebuild-checks`: how the rebuild is compared with the list and the scan, and what happens to a failure.
- `rebuild-review-page`: the page on which the user reviews the list, the pictures and the checks.

### Modified Capabilities

- `infra-ci-workflows`: the gates also cover `rebuild/`.
- `meta-change-lifecycle`: tasks that need modelling judgment go to the modelling agent.

## Impact

- **Code:** new `rebuild/` and its tests in `tests/`. `rebuild/` uses `lidar_to_3d.blender`, `ply` and `workers`; nothing in `src/` changes.
- **Dependencies:** Pillow and Playwright, in the `dev` group only. Pillow draws the sections and writes the page's pictures. Playwright tests the page in a browser, for which Chromium joins both dev shells.
- **Configuration:** `.raise.json`, `flake.nix`, `pyproject.toml`, `uv.lock`, `scripts/project.sh`, `openspec/config.yaml`, `CLAUDE.md`, `.claude/agents/modeller.md`.
- **Disk:** about 3 GB in `out/church/`, which git ignores.
- **People:** the change stops twice, once to hand over to the modelling agent and once for the user's review of the list.
