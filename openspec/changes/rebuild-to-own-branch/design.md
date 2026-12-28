# Design

## Context

Everything the experiment added to or changed on `main` lies between `5fca64c` and `b115aa6`. Only eleven files that existed before were edited; the rest was added, and nothing was deleted. At `5fca64c` no file contains the words "rebuild" or "modeller".

## Goals / Non-Goals

**Goals:** `git diff --stat 5fca64c HEAD` lists only the exceptions in the proposal.

**Non-Goals:** any change to the branch `rebuild`, to `src/` or to the history. New tests: the diff against `5fca64c` proves more than a test could.

## Decisions

- **Restore from git, not by hand.** Added files go with `git rm`, edited ones come back with `git checkout 5fca64c -- <files>`. Reverting the seven commits one by one would give the same tree with more steps and conflicts.
- **The live specs change in the archive step**, as in every change. So the diff is read twice: after the tasks it still lists `openspec/specs/`, after the archive it does not.
- **`retire_capabilities: true` in `.openspec.yaml`.** Without it OpenSpec refuses to delete a spec that has no requirement left.
- **The picture in the README comes from the branch by its raw address**, so `main` carries no image. It breaks if the branch is renamed or deleted.

### Text for `README.md`, after "How it works"

```markdown
## Experiment: a church rebuilt by an agent

On the branch [`rebuild`](https://github.com/mzsbz/lidar-to-3d/tree/rebuild) an AI agent, Claude Opus 5.6 in Claude Code, modelled the church of the sample scan anew in Blender, with the scan as its blueprint. It is experimental: one building, and no feature of this program. The pictures and results are in that branch's README.

[![The rebuilt church in the late afternoon](https://raw.githubusercontent.com/mzsbz/lidar-to-3d/rebuild/docs/images/rebuild/main.jpg)](https://github.com/mzsbz/lidar-to-3d/tree/rebuild)

The scan: Good Death's Church, scanned by Paiva, Cogima, Dezen-Kempter and Carvalho, published at [doi.org/10.5281/zenodo.2609498](https://doi.org/10.5281/zenodo.2609498) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
```

### Text for `docs/HANDOFF.md`

"Open arcs" says "None at the moment." again. "Next up" loses its first paragraph and opens with this one, before "Work on the program itself stopped":

```markdown
The rebuild of the church, an experiment, is finished and lives on the branch `rebuild`; its open problems are the issues with the label `rebuild`. Never merge `main` into that branch without reading [the branch's own HANDOFF](https://github.com/mzsbz/lidar-to-3d/blob/rebuild/docs/HANDOFF.md) first: an ordinary merge would delete the rebuild there.
```

### Text for `docs/CLOSED.md`, as the newest bullet

```markdown
- **2026-12-29 — `agent-rebuild` closed**: an agent rebuilt the church of the sample scan in Blender scripts, with the scan as blueprint. It is an experiment and lives on the branch `rebuild`, not on `main`. Record: [arc.md](https://github.com/mzsbz/lidar-to-3d/blob/rebuild/docs/arcs/closed/2026-12-29-agent-rebuild/arc.md).
```

## Risks / Trade-offs

- [The branch is not on GitHub when this merges, so `main` has dead links and no copy of the rebuild in its tree] → task 1.1 checks this before anything is removed.
- [Someone merges `main` into `rebuild` and deletes the rebuild there] → both HANDOFF files warn. The merge with `-s ours` right after this lands removes the danger for later merges.
