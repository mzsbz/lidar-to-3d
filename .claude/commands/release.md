Cut a release by driving `scripts/release.mjs` through the chat flow. The script's two readline prompts (bump level, push) MUST NEVER fire under this command — pass `--bump=<level>` and `--no-push` so the corresponding prompts are suppressed.

## Pre-flight (do these before invoking the script)

1. List any subdirectories of `openspec/changes/` other than `archive/`. Each one is an in-flight change. For each offender, surface its slug in chat and ask how to resolve it: a change directory on `main` was never archived on its branch. Do NOT invoke `scripts/release.mjs` until the offender list is empty.
2. Run `git status --porcelain`. If the output is non-empty, surface it verbatim in chat and ask the user to commit or stash before continuing. Do NOT invoke `scripts/release.mjs` until the working tree is clean.
3. Run `git fetch origin main` before invoking the script, so the script's fetch-free `origin/main` sync comparison runs against fresh remote-tracking refs. If the fetch fails (e.g. offline), tell the user the sync check will run against a stale `origin/main` and ask whether to continue.
4. Run `sh scripts/project.sh gates` before the first dry-run pass. It MUST be fully green — this is deliberately stricter than the repository's "no NEW failures" baseline. On any failure, surface the failing output verbatim in chat and do NOT proceed; the user MAY explicitly override (e.g. "release anyway"), which you SHALL acknowledge in chat before continuing.
5. Run `npx -y gh-axi pr list --state open` and check for any PR whose head branch matches `change/*`. Each one is an unmerged in-flight change. For each offender, surface its number, title, and branch in chat and stop — those changes must be merged (or closed) before releasing. Do NOT invoke `scripts/release.mjs` until there are zero open `change/*` PRs.

## Change-branch/worktree offenders (surface-and-recover)

`scripts/release.mjs` itself refuses to run while any local branch matches `change/*` (every change worktree has one) — this is an unbypassable self-check the script runs before mutating anything. If any script invocation below (`--dry-run` or mutating) aborts naming such offenders:
- Surface each offender slug in chat; `node scripts/change.mjs list` gives its worktree.
- Offer `/opsx:archive <slug>`, which closes out a merged change (merge it first if it hasn't landed).
- Do NOT re-run `scripts/release.mjs` until the offender list is resolved and the script exits clean.

## Dry-run pass 1: recommendation

Invoke `node scripts/release.mjs --dry-run` (no `--bump` flag). Surface the script's recommendation analysis verbatim in chat (current version, previous tag, archived-change list, and whatever the project's recommendation step reports). Then ask the user to pick `patch`, `minor`, or `major`.

## Dry-run pass 2: full plan

Once the user picks a level, compose a one-sentence, plain-language summary of the release from the archived-change list surfaced in pass 1. Write it to a scratchpad file using the Write tool (no shell interpolation involved — the file may freely contain quotes, backticks, `$`, or an em-dash), and surface the exact file content in chat. Then invoke `node scripts/release.mjs --dry-run --bump=<picked> --summary-file=<absolute-path>`. Surface the full output verbatim. Ask for explicit confirmation before continuing to the mutating run. Do NOT proceed without an explicit "yes" from the user. If the user wants a different summary, rewrite the file and re-run this pass.

## Mutating run

On confirmation, invoke `node scripts/release.mjs --bump=<picked> --no-push --summary-file=<same absolute path>`, with the file content byte-identical to what the user reviewed in the dry-run — do NOT rewrite the file between the pass-2 dry-run and this invocation.

<!-- FILL IN: what the project's mutating run actually does (e.g. bump workspace versions, prepend CHANGELOG.md, create the `chore(release): v<new>` commit, create the annotated tag `v<new>`), and any project-specific artifact the user should check afterwards. -->

After the script exits successfully, surface in chat:
- the new tag name (`v<new>`)
- the commit SHA (`git rev-parse HEAD`)
- the remote (`origin`)

## Push decision

Ask the user whether to push. On `y` or `yes`, run `git push origin HEAD v<new>` as one operation. On any other answer, leave the tag local and print the exact command the user can run later: `git push origin HEAD v<new>`.

## Hook failure during the mutating run

If `scripts/release.mjs --bump=<picked> --no-push --summary-file=<path>` exits non-zero because a git hook failed during the release commit:
- Surface the hook's stdout and stderr verbatim in chat before suggesting next steps.
- Do NOT re-run the script blindly.
- Do NOT pass `--no-verify` to bypass the hook — investigate the underlying failure instead.
- The script prints a recovery command listing the mutated files and the `git add / git commit / git tag` sequence to run after the user fixes the hook failure. Surface that recovery command and wait for guidance.

## Guardrails

- Never let either readline prompt (`Bump level (patch/minor/major)?`, `Push commit and tag to origin? (y/N)`) fire. The corresponding flag is always passed.
- Never pass `--no-verify`, `--force`, `--force-with-lease`, `--no-gpg-sign`, or any other flag that skips hooks, bypasses signing, or rewrites remote refs.
- The summary is always delivered via a scratchpad file and `--summary-file=<path>`, never via a shell-quoted `--summary=` argument — this is structurally immune to shell quoting, so the sentence may contain quotes, backticks, `$`, or an em-dash. Pass the identical, unmodified file on the pass-2 dry-run and the mutating run so the user reviews exactly what gets committed.
- If the user aborts at any prompt, stop immediately. Do not retry without instruction.
