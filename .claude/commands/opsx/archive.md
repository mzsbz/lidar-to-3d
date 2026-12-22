---
name: "OPSX: Archive"
description: Update the live specs, archive the change on its branch, open the pull request, and close out after the merge
category: Workflow
tags: [workflow]
---

Finish one built change. Specs, code and the archived change land together in one pull request, so nothing is left to do on `main`. This runs in the parent session. The `archive` subagent does the work with OpenSpec's own `openspec-archive-change` skill.

**Input**: a change name. Without one, run `node scripts/change.mjs list`: use the only change listed, or ask which.

1. **If its pull request is already merged, go to step 5.** Check with `gh pr list --head change/<name> --state all --json number,state`. This is how a merge that nobody was watching gets closed out.

2. **Spawn the `archive` subagent** with the change name, the worktree path and the `apply` subagent's full report, which is its evidence for the pull request. If the build ran in another session, say that there is no report. If it asks what to do with a closing arc's map, put that to the user. File any finding it stages as in `/opsx:apply` step 2, then tell it to continue.

3. **Watch the pull request.** Run this under `Monitor` with `persistent: true`; it prints one line when something needs you:
   ```bash
   sh scripts/watch-pr.sh <NN>
   ```

4. **Act on the line:**
   - `MERGED`: step 5.
   - `CHECKS_FAILED <names>` or `CHANGES_REQUESTED`: send the details to the `apply` subagent with the `change.mjs pr` command from the archive report. It fixes, pushes and refreshes the body. Before sending, note the head commit (`gh pr view <NN> --json headRefOid -q .headRefOid`) and, for a review, the time of the latest changes-requested review. Then watch again with both, so the same event does not fire twice:
     ```bash
     BASE_OID=<head sha> BASE_REVIEW_TS=<submittedAt> sh scripts/watch-pr.sh <NN>
     ```
   - `CONFLICT`: another change landed first and this one no longer merges. Send it to the `apply` subagent the same way, and watch again with `BASE_OID`.
   - `CHECKS_MISSING`, `CLOSED` or `WATCH_EXPIRED`: tell the user and stop. The worktree stays.

5. **Close out**, from the main checkout:
   ```bash
   node scripts/change.mjs finish <name>
   ```
   It posts the closing report, closes the tracking issue, returns the worktree and deletes the branch. If it refuses, show the reason; do not do its steps by hand.

## A dropped or superseded change

`finish` only closes out merged work. When the user drops a change, or another one replaces it:

1. File any finding still in the worktree's `.raise/`, and close its pull request if one is open.
2. Write the closing comment to a file: `Dropped.` or `Superseded by #<n>.`, then a `## Why` section with what undercut it. Then close the issue:
   ```bash
   npx -y gh-axi issue close <n> --reason not_planned --comment "$(cat <file>)"
   ```
3. Show the user what is on the branch and uncommitted in the worktree. This deletes it, so run it only once they agree:
   ```bash
   treehouse return <worktree> --force
   git branch -D change/<name>
   ```

An issue that never had a change needs only step 2.
