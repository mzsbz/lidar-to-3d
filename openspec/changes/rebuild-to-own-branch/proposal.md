# Proposal

Tracking issue: #74

## Why

The rebuilt church is a finished experiment about one building and no feature of the program, but it is most of what `main` holds: about 87,000 lines in 350 files, two more Python packages, a browser in the dev shell and its own rules for agents. The user asked to move it to a branch of its own. The branch `rebuild` has all of it; this change takes it out of `main`.

## What Changes

- **The target:** the tree of `main` becomes that of commit `5fca64c`, the last one before the experiment. `src/` has not changed since then.
- **The only exceptions:**
  - `README.md`: a short section about the experiment, with one picture and a link to the branch
  - `docs/HANDOFF.md`: no open arc, and where the rebuild lives
  - `docs/CLOSED.md`: a bullet for the arc `agent-rebuild`, linking its record on the branch
  - `.raise.json`: keeps the area `rebuild`, because issues with that label stay open and new ones may be filed from `main`
  - the archived entry of this change
- **What leaves with the rest:** `rebuild/`, its tests, the agent `modeller`, the arc's folder, the archived changes `rebuild-*`, the nine specs `rebuild-*` and one requirement each in two other specs.
- History is not rewritten and nothing is force-pushed: the old commits stay on `main`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

Removed completely, each kept on the branch `rebuild`:

- `rebuild-assembly`
- `rebuild-blueprint`
- `rebuild-checks`
- `rebuild-film`
- `rebuild-kit`
- `rebuild-outlines`
- `rebuild-parts-list`
- `rebuild-review-page`
- `rebuild-surroundings`

One requirement removed from each:

- `infra-ci-workflows`: "The gates cover the rebuild folder"
- `meta-change-lifecycle`: "Modelling goes to the modelling agent"

## Impact

- **The program** does not change. No release is due.
- **Setup and gates** get lighter: Pillow, Playwright and Chromium go, and so do the tests of the rebuild.
- **The branch `rebuild`**: an ordinary merge of this change into it would delete the rebuild there. That branch's `docs/HANDOFF.md` says how to merge it.
- **Links** to `rebuild/` on `main` in old issues and pull requests no longer work. The same paths work on the branch.
