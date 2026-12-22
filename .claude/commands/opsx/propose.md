---
name: "OPSX: Propose"
description: Plan a new change - tracking issue, treehouse worktree, and every OpenSpec planning artifact
category: Workflow
tags: [workflow]
---

Plan one change. This runs in the parent session, which owns the conversation and every issue write. The `propose` subagent writes the plan with OpenSpec's own `openspec-propose` skill.

**Input**: what the user wants to build, or an existing issue number.

1. **Settle what is being built.** Ask when an ambiguity would change scope or behaviour. Derive a kebab-case change name.

2. **Get the tracking issue.** If the user named one, use it. Otherwise run `opsx:raise` inline with the problem the change addresses and act on its verdict:
   - `file`: file it through `node scripts/raise-issue.mjs` with `--label change` and one area label. The title is a plain sentence about the problem, never the change name. The body opens with a line saying which change it tracks, then `## Summary`.
   - `comment-on <n>` or `duplicate-of <n>`: adopt issue `<n>`.

   If the change replaces another open issue, close that one as `/opsx:archive` describes under "A dropped or superseded change".

3. **Start the change.** From the main checkout:
   ```bash
   node scripts/change.mjs start <name>
   ```
   It leases a treehouse worktree on `change/<name>`, installs dependencies, and prints the path. If it refuses, show the reason and stop.

4. **Spawn the `propose` subagent** with the change name, the issue number, the worktree path, and what was settled in step 1.

5. **Close the loop.** File each finding it staged (`opsx:raise`, step 5). Apply the issue body it staged, then show the user the plan and any open questions:
   ```bash
   npx -y gh-axi issue edit <n> --add-label change --body-file <worktree>/openspec/changes/<name>/issue-body.md
   ```

Stop there. The user reviews the plan and runs `/opsx:apply`.
