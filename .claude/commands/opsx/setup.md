---
name: "OPSX: Setup"
description: Set up a freshly scaffolded project - fill in its toolchain, checks and CI, prove the checks work, and create its GitHub repository
category: Workflow
tags: [workflow, setup]
---

Set up this project, once, right after `init`. This runs in the main checkout, on `main`: there is no history to protect yet, so it needs no issue and no worktree.

**Input**: optionally what the project is for. If `scripts/project.sh` already holds the project's own commands, say that setup was done before and stop.

1. **Check the machine.** `git`, `node`, `gh`, `treehouse`, `openspec` and `claude` must be on PATH, and `gh auth status` must pass. If something is missing, name all of it, point to `SETUP.md` in the harness repository (`repo` in `.harness.json`), and stop.

2. **Ask, in one round.** Skip what the user already said or the files already show:
   - What is the project for, and who uses it?
   - Which language and tools? Suggest one stack with a reason when the user is unsure.
   - Does it need anything besides that language's packages, such as ffmpeg, a database or a GPU library?
   - Which two to five areas will issues fall into (`capture`, `reports`, ...)?
   - Create the GitHub repository now? Under which owner, private or public?

3. **Write the toolchain.** Use the stack's standard tools and newest stable versions, and the smallest program that has one real test. Do not build features.
   - `scripts/project.sh`: replace both bodies and delete the npm check. `setup` installs from a lockfile. `gates` runs lint, typecheck and tests, and stops at the first failure.
   - `.gitignore`, for what the tools generate.
   - **`flake.nix` only when needed**: when the project uses something its package manager cannot install and pin, such as ffmpeg. Its `devShells` hold that and the language's own tools. `scripts/project.sh` enters it by itself. Nix only sees files git knows, so `git add` the flake, and commit `flake.lock`.
   - `.github/workflows/ci.yml`: what the runner needs before `sh scripts/project.sh setup`. With a flake that is only a step that installs Nix; otherwise the language's setup action.

4. **Fill in what the harness asks.** `grep -rn "FILL IN" .` lists the places.
   - `CLAUDE.md`: the playbook, one row per kind of change, with commands that work here. With a flake, write them as `nix develop --command ...`. Delete the example rows.
   - `openspec/config.yaml`: two or three lines of context, and terms with one agreed meaning.
   - `.raise.json`: add the areas next to `infra`, which stays for CI and tooling.
   - `docs/HANDOFF.md`: what the project is and what comes next.
   - `.claude/settings.json`: swap the npm commands for this project's, if it does not use npm.
   - Leave the release command, the weekly report and the end-to-end CI step until the project has something to put there.

5. **Add OpenSpec's skills**, then check:
   ```bash
   openspec config profile core
   openspec init --tools claude --scope project
   node scripts/check-openspec.mjs
   ```
   It suggests deleting the `/opsx:*` commands as leftovers. Keep them.

6. **Prove the checks.** Run `sh scripts/project.sh setup`, then `gates`, which must pass. Then plant one mistake at a time: a failing test, a type error, a lint error. `gates` must fail each time, and for that reason. Take each one out again, and finish with a passing run. A check that lets its mistake through is not done: fix it. If the language has no type checker, say so instead.

7. **Commit** everything as `chore: set up the project`, after `git init -b main` if there is no repository yet, and `git config core.hooksPath .githooks`.

8. **Create the GitHub repository**, only with a yes from step 2. Pushing runs the same checks once more.
   ```bash
   gh repo create <owner>/<name> --private --source . --remote origin --push
   gh api -X PATCH repos/<owner>/<name> \
     -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
     -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY \
     -F delete_branch_on_merge=true
   node -p "const c = require('./.raise.json'); [...c.kind, ...c.area].join('\n')" |
     while read -r label; do gh label create "$label"; done
   ```
   A label that already exists prints an error and stays as it is. If the repository exists already, add it as `origin` and push instead.

9. **Report** in a few plain sentences: what was set up, each planted mistake with the line that caught it, what is still marked `FILL IN`, and that CI first runs on the first pull request. End with a first change to propose with `/opsx:propose`.
