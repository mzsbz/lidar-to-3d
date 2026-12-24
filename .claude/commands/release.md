Cut a release by driving `scripts/release.mjs` through the chat flow. The script checks the git state, sets the version, puts the notes into `CHANGELOG.md`, commits and tags. It asks nothing and never pushes: every decision is taken in chat and passed as an option. Nothing is pushed or published without a yes from the user for this release.

uv is only in the project's dev shell, so every call of the script below goes through `nix develop --command`. The contract is `openspec/specs/release-workflow`.

## Pre-flight (do these before invoking the script)

1. List any subdirectories of `openspec/changes/` other than `archive/`. Each one is an in-flight change. For each offender, surface its slug in chat and ask how to resolve it: a change directory on `main` was never archived on its branch. Do NOT invoke the script until the offender list is empty.
2. Run `git status --porcelain`. If the output is non-empty, surface it verbatim in chat and ask the user to commit or stash before continuing. Do NOT invoke the script until the working tree is clean.
3. Run `git fetch --tags origin main`, so that the script compares against what is on GitHub now. If the fetch fails (e.g. offline), show the error, stop, and ask the user to say when to try again. Do NOT invoke the script: it asks GitHub for the tags and cannot work without a connection.
4. Run `npx -y gh-axi pr list --state open` and check for any PR whose head branch matches `change/*`. Each one is an unmerged in-flight change. For each offender, surface its number, title, and branch in chat and stop — those changes must be merged (or closed) before releasing. Do NOT invoke the script until there are zero open `change/*` PRs.
5. Run `sh scripts/project.sh gates`. It takes about 6 minutes. It MUST be fully green — this is deliberately stricter than the repository's "no NEW failures" baseline. On any failure, surface the failing output verbatim in chat and do NOT proceed; the user MAY explicitly override (e.g. "release anyway"), which you SHALL acknowledge in chat before continuing. Say then that the push runs the same gates and will be refused while they fail.

## Change-branch/worktree offenders (surface-and-recover)

The script itself refuses to run while any local branch matches `change/*` (every change worktree has one). This check cannot be bypassed and comes before any change. If any invocation below aborts naming such offenders:

- Surface each offender slug in chat; `node scripts/change.mjs list` gives its worktree.
- Offer `/opsx:archive <slug>`, which closes out a merged change (merge it first if it hasn't landed).
- Do NOT re-run the script until the offender list is resolved.

If the script stops for another reason, such as a tag that is only on one side or a version that was changed by hand, surface its message and settle it with the user. Never change a tag, the version or the lock file on your own to get past it.

## Dry-run pass 1: report

Invoke:

```sh
nix develop --command node scripts/release.mjs --dry-run
```

Surface the report in chat: the version, the newest tag, and the changes archived since then.

**The first release** (the report says `Newest tag: none`): name the version from the report as the one to release. There is no level to pick. Pass no `--bump` in any invocation.

**Every later release:** read the `proposal.md` of each listed change under `openspec/changes/archive/`, recommend a level and give the reason. While the version starts with 0, new abilities or changed behaviour call for `minor`, and pure fixes for `patch`. Then ask the user to pick `patch`, `minor`, or `major`. The pick is theirs, whatever you recommended.

## Dry-run pass 2: notes and full plan

1. **Gather the material.** Read the proposals of the listed changes, and the open issues with `gh issue list --state open`. For a first release, `README.md` says what the tool does.
2. **Write the notes** for people who use the tool, short and in plain words: what they can now do or will notice, and the known problems they can run into.
   - No list of internal changes, no names of changes, and no issue that a user never meets.
   - Headings from `###` down, because the notes stand below a `##` heading in `CHANGELOG.md`.
   - Only full links, starting with `https://`: the release page cannot follow relative ones.
   - Nothing private: no path of anybody's machine, no name or address that is not public already.
3. **Put them into a scratchpad file** with the Write tool, never through the shell, and surface the exact file content in chat.
4. **Invoke the dry run** with that file, and with the level unless it is the first release:

   ```sh
   nix develop --command node scripts/release.mjs --dry-run --bump=<picked> --notes-file=<absolute path>
   ```

   Surface the full output verbatim: the report, the new section of `CHANGELOG.md`, and the commands with the commit message and the tag.
5. **Ask for explicit confirmation.** Do NOT proceed without an explicit "yes" from the user. If they want other notes, rewrite the file, surface it, and run this dry run again.

## Mutating run

On confirmation, invoke the script with the options of the confirmed dry run, without `--dry-run`:

```sh
nix develop --command node scripts/release.mjs --bump=<picked> --notes-file=<same absolute path>
```

Do NOT touch the notes file between the dry run and this call, nor before the release page is created: all three use the bytes that the user reviewed.

The script puts the notes into `CHANGELOG.md`, raises the version in `pyproject.toml` and `uv.lock` (not for a first release), commits these files as `chore(release): v<new>` and creates the annotated tag `v<new>`. All of this is local. If it exits non-zero, go to "Failure during the mutating run".

After it succeeded, surface in chat:

- the new tag name (`v<new>`)
- the commit SHA (`git rev-parse HEAD`)
- the remote (`origin`)

## Publishing

Ask once, naming both steps: whether to push the release to GitHub, and to publish its release page there. If the script reported other commits that are not on `origin/main`, say that the push publishes them too.

On `y` or `yes`:

1. Push the commit and the tag as one operation. The pre-push hook runs the full gates, about 6 minutes, so give the call a limit of at least 15 minutes, and run it in the background where a call cannot last that long. Wait for its end.

   ```sh
   git push --atomic origin HEAD v<new>
   ```

2. Only after the push succeeded, create the page for the tag that is now there:

   ```sh
   gh release create v<new> --verify-tag --title "lidar-to-3d <new>" --notes-file <same absolute path>
   ```

3. Surface the link that `gh` printed.

On any other answer, do neither. Leave the commit and the tag local and print both commands, with the real version, for later. Say that the notes file is temporary: if it is gone by then, the notes can be taken from the section of this version in `CHANGELOG.md`, without its `##` heading. Say also that the script refuses the next release until this one is published or undone.

**The push was refused**, by the pre-push hook or by GitHub:

- Surface the output verbatim. Create no release page.
- Nothing is published: with `--atomic`, neither the commit nor the tag is on GitHub. If the call was cut off instead of refused, look first: `git ls-remote origin main v<new>`.
- If the cause was a passing one, such as the connection, offer to run the same push again.
- If something has to be fixed or fetched first, the release has to be made again after it. Undoing the prepared one takes the two commands below. Run them only after the user agreed, only while `git status --porcelain` prints nothing, and only if `git rev-parse HEAD` and `git rev-parse "v<new>^{commit}"` print the same commit. Then start again at the pre-flight.

  ```sh
  git reset --hard "v<new>~1"
  git tag -d v<new>
  ```

**The release page failed** after the push succeeded: the release itself is published, so undo nothing and push nothing. Surface the error and, once its cause is settled, repeat only `gh release create`.

## Failure during the mutating run

If the mutating run exits non-zero, because a git hook refused the commit or for another reason:

- Surface the output verbatim in chat, the hook's stdout and stderr included, before suggesting next steps.
- Do NOT re-run the script blindly, and do NOT amend: the release commit may not exist.
- Do NOT pass `--no-verify` to bypass a hook — investigate the underlying failure instead.
- If it failed after its first change, the script printed two sets of commands: the ones that finish the release once the cause is fixed, and the ones that undo it. Surface both and wait for the user to choose. Run them from the root of the repository, in the dev shell, exactly as printed.
- After finishing it that way, continue at "Publishing". After undoing it, start again at the pre-flight.

## Guardrails

- Never push, and never create a release page, without a yes from the user for this release.
- Never pass `--no-verify`, `--force`, `--force-with-lease`, `--no-gpg-sign`, or any other flag that skips hooks, bypasses signing, or rewrites remote refs.
- The notes always travel as a file written with the Write tool, never as text in a shell command, so they may contain quotes, backticks, `$`, or an em-dash.
- A published release is never changed or deleted by this command. A mistake in it is fixed by the next release.
- If the user aborts at any point, stop immediately. Do not retry without instruction.
