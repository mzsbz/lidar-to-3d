# scripts/

Repo scripts. Per `meta-repo-hygiene`, a script written for a single change is
deleted when that change archives; a script intended for reuse is listed in
the harness inventory below — inventory membership is what distinguishes a
standing harness from a stale one-off.

## Harness inventory

| Script | Role |
| --- | --- |
| `harness-sync.mjs` | Move to a harness version (`update`), show local drift (`diff`), fetch a new harness file (`copy`) — see `.harness.json` for the pin |
| `project.sh` | The project's own toolchain: `setup` installs dependencies, `gates` runs lint, typecheck and tests. Called by `change.mjs start`, the pre-push hook and CI. CI passes `--ci`, which leaves out Blender and the tests marked `blender` or `gpu` |
| `change.mjs` | The git, treehouse and GitHub side of one change: `start` leases its worktree, `list` finds it, `pr` checks it is complete and opens the pull request, `finish` closes the issue and returns the worktree |
| `check-tasks-verify.mjs` | Rails check: every change task carries a concrete Verify clause |
| `check-spec-purpose.mjs` | Rails check: every capability spec has an authored Purpose |
| `check-arc-status.mjs` | Rails check: every `docs/arcs/**/arc.md` header block is machine-parseable |
| `check-openspec.mjs` | The OpenSpec CLI is within the range `harness.manifest.json` supports, and its skills are installed here. Run by `change.mjs start` and `harness-sync update`; not in the hook or CI, which have no OpenSpec CLI |
| `claude-headless.sh` | The hardened unattended `claude -p` invocation (auto permissions, no prompts, fuses, JSON result); every headless caller goes through it |
| `weekly-claude.sh` | Cron driver for the weekly `claude -p` routines — PATH repair, log, dirty-tree refusal and artifact gate around `claude-headless.sh` |
| `watch-pr.sh` | The merge watch: blocks until a pull request merges, closes, fails CI, gets a new changes-requested review, or the ~6 h deadline passes, then prints one line. Run by the parent session under `Monitor`. |
| `raise-issue.mjs` | Issue-intake gate: the only sanctioned route to a new GitHub issue — reads the open backlog, refuses an unacknowledged near miss (2), a normalized-title duplicate (3), an off-taxonomy label set (4), or a code-shaped title / Summary-less body (5), then creates or comments. Taxonomy in `.raise.json` |
| `guard-subagent-issue-writes.mjs` | `PreToolUse` Bash hook registered in `.claude/settings.json`: refuses a subagent's GitHub issue write (`gh` / `gh-axi` issue mutations, `gh api` issue writes, `raise-issue.mjs`, looking through chains, `bash -c`, `eval` and substitutions) and tells it to stage in `.raise/` instead. The parent session is never judged. Unparseable input is allowed |
| `release.mjs` | Prepares a release: unbypassable git-state checks, then the version, `CHANGELOG.md`, the commit and the tag. `--dry-run` shows it and changes nothing. It never pushes, runs in `nix develop`, and is driven by `/release` |

## `.raise.json` — the intake taxonomy

`raise-issue.mjs` reads its label sets from `.raise.json` at the repo root, a
hand-maintained sibling of `.harness.json` (kept separate because
`harness-sync update` rewrites the pin file on every bump). JSON carries no
comments, so the schema lives here and in `.claude/commands/opsx/raise.md`:

| Key | Type | What it does |
| --- | --- | --- |
| `kind` | array of label names | the closed set every filing draws its one *kind* label from |
| `area` | array of label names | the closed set every filing draws its one *area* label from |
| `excludeLabels` | array of label names | issues carrying any of these are invisible to candidate surfacing and to triage |
| `surfaceThreshold` | number, 0-1 | similarity cutoff above which an open issue is surfaced for acknowledgment; `0.0` surfaces anything sharing a significant word |

The scaffolded default carries a single generic area (`infra`). Fill in the
real areas for this repository before the gate is useful — a taxonomy that
answers every filing with `infra` is not a taxonomy.

<!-- FILL IN: add project scripts here as they earn reuse across changes -->
