---
name: "OPSX: Apply"
description: Build a planned change, archive it, and open its pull request
category: Workflow
tags: [workflow]
---

Take one planned change to a pull request that is ready to merge. This runs in the parent session. The `apply` subagent writes the code with OpenSpec's own `openspec-apply-change` skill.

**Input**: a change name. Without one, run `node scripts/change.mjs list`: use the only change listed, or ask which. Changes live in treehouse worktrees, so an empty `openspec list` in the main checkout means nothing.

1. **Spawn the `apply` subagent** with the change name and worktree path. One subagent per change; several can run at once. If it pauses with a question, settle it with the user and send the answer back with `SendMessage`.

2. **File what it staged.** For each `.raise/<NN>` pair in its report, act on the verdict through `node scripts/raise-issue.mjs`, then delete the pair. A finding named only in a report is lost, and `change.mjs pr` refuses while one is unfiled.

3. **Archive and open the pull request.** When every task is done, continue with `/opsx:archive <name>`, unless the user asked to stop after the build.
