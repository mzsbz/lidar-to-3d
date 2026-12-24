# Design

## Context

`scripts/release.mjs` runs five checks of the git state and then calls four functions that throw. Nobody has run it to its end, and it has no test. The other `.mjs` scripts have none either. They come from the harness, but this one belongs to the project, so a harness update leaves it alone.

Facts that shape the plan, all tried on 2026-12-24 with uv 0.13.10 and git 2.56.1:

- `uv version <x> --no-sync` changes one line in `pyproject.toml` and one in `uv.lock`, also in a copy of this project with its 66 packages. `uv lock --check` passes afterwards.
- `uv version --bump minor --dry-run --short` prints the next version and changes nothing.
- uv is only in the dev shell. Node, git and `gh` come from the machine, and in CI Node comes from `setup-node`. `nix develop` keeps the `PATH`, so Node 24 is found in the default shell and in the one for `--ci`.
- In a linked worktree, git gives the pre-push hook a `GIT_DIR` that points to this repository. A test that runs git and inherits it would commit and tag here instead of in its own folder.
- `git push origin HEAD v1` is not one operation. When GitHub refuses the branch because it has moved on, the tag is published anyway. With `--atomic`, neither is.

The package has no `--version` option and no version in its code, so nothing else has to follow.

## Goals / Non-Goals

**Goals:** a release that a person can check before each step, and can repair after a failed one.

**Non-Goals:** releasing 0.1.0, attached files, and a script that guesses the level.

## Decisions

### 1. The script asks nothing and never pushes

The two prompts, `--no-push` and the push itself go. `/release` always had to suppress them, and a script that cannot push cannot publish by accident. It ends by printing the push command. Keeping them would leave a second way to publish, one that skips the release page and would need tests of its own.

A run with `--dry-run` alone reports. Every other run needs `--notes-file`, the name `gh` uses for the same file. Wrong options exit with 2 and everything else with 1, as today.

### 2. One comparison covers all cases of an existing tag

The script compares the `v*` tags here with those of `git ls-remote --refs --tags origin`, names and hashes. They have to be the same. This catches a tag that exists on one side only, one that was moved, and a release that was prepared but never pushed. Without it, a machine that has not fetched the tags would take the next release for the first.

The newest tag of the form `v1.2.3`, sorted as a version, has to match `pyproject.toml`. The next version is therefore always higher than every tag.

This needs `origin`, so an offline run stops, dry runs included. The checks of the git state stay as they are and come first.

### 3. uv does the versions

`uv version --short` reads the version, `--bump … --dry-run --short` works out the next, `uv version <new> --no-sync` writes both files, and `uv lock --check` says whether the lock file fits, which is what `uv sync --locked` asks too. A first release skips the writing. If uv is missing, the script says to run it through `nix develop --command`; `/release` does so.

### 4. The plan is a list of commands, and the same list is shown, run and repaired from

After the checks, the script knows the new text of `CHANGELOG.md` and these commands:

```sh
uv version 0.2.0 --no-sync        # not for a first release
git add CHANGELOG.md pyproject.toml uv.lock
git commit -m "chore(release): v0.2.0" -m "The notes are in CHANGELOG.md."
git tag -a v0.2.0 -m "lidar-to-3d 0.2.0"
```

A dry run prints them. A real run writes `CHANGELOG.md` and then runs them, with their output going straight to the terminal. When one fails, the script prints that one and the rest as the way to finish. So the way out is not a second copy that can go stale. The version is checked to be three numbers before it gets into a command.

To undo, it prints `git reset --hard <commit before>` and `git clean -f CHANGELOG.md`. The second is for a first release that fails before `git add`. Nothing else can be lost, because the working tree was clean. The tag comes last, so a failed run never leaves one.

The script does not undo by itself: after a hook has failed, a person wants to see the state it failed on.

### 5. The changelog

```markdown
# Changelog

## 0.2.0 (2027-01-15)

<the notes>

## 0.1.0 (2026-12-30)
```

The new section goes right below the title. The date is the local one. White space at the ends of the notes is trimmed; nothing else changes. Headings inside the notes start at `###`; the command sees to that, and the user sees the section before saying yes.

### 6. Report, not recommendation

The script lists the folders in `openspec/changes/archive` that the newest tag does not have. Whether something is a new ability or a fix takes reading the proposals, so `/release` recommends the level, and the user picks. The open issues are read by the command too.

### 7. Publishing

`/release` asks once, naming both steps, then runs `git push --atomic origin HEAD v<version>` and `gh release create v<version> --verify-tag --title "lidar-to-3d <version>" --notes-file <the same file>`. The push runs the full gates, about 6 minutes, so it gets a limit of at least 15 minutes, in the background where a call cannot last that long.

If the user says no, the scratch file may be gone by the time they change their mind. The notes are then taken from `CHANGELOG.md`.

### 8. Tests run the real script in a repository of their own

`tests/test_release.py` is an ordinary pytest file without a marker, so it runs in the local gates, the pre-push hook and CI. Each test builds a small project in `tmp_path` with its own copy of `scripts/release.mjs`, a `uv.lock`, an archived change and a local bare repository as `origin`. The script finds its repository from where it lies, so the copy works on that one.

Every process a test starts gets an environment made from a short list: `PATH`, uv's Python settings, `UV_OFFLINE=1`, and a home and a uv cache in `tmp_path`. No `GIT_*` variable and no login gets through. Removing only `GIT_DIR` would leave the next such variable open.

Node is not added to `flake.nix`. The pre-push hook and the `change.mjs` rail need the machine's Node already, and CI pins it for the harness's scripts. A second Node in the dev shell could differ from that one. Without Node the tests fail; they do not skip.

## Risks / Trade-offs

- **[The tests do not cover `/release` itself or GitHub.]** The command is a text for an agent, and `gh release create` cannot be tried without publishing. → The tests run the push command the script prints, against the local `origin`. The options of `gh` were checked in its help. 0.1.0 will be the first real use, and the user approves each step.
- **[A declined release blocks the next one.]** Its tag is not on `origin`, so the script stops. → This is wanted. The message says to publish the tag or delete it.
- **[A fix after the release commit means starting over.]** If the pre-push gates fail, nothing is published, but the local commit and tag exist. → `/release` runs the same gates before the first dry run, and its section on failures says how to undo a prepared release.
