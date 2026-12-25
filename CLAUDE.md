# lidar-to-3d — working agreements

## 1. Ask questions

Don't assume. Don't hide confusion. Surface tradeoffs.

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them, don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Get it right

- When making technical decisions, do not give much weight to development cost.
Instead, prefer quality, simplicity, robustness, scalability, and long term maintainability.
- When doing bug fixes, always start with reproducing the bug in an E2E setting as closely aligned with how an end user would experience it as possible. This makes sure you find the real problem so your fix will actually solve it.
- When end-to-end testing a product, be picky about the UI you see and be obsessed with pixel perfection. If something clearly looks off, even if it is not directly related to what you are doing, fix it along the way.
- Apply that same high standard to engineering excellence: lint, test failures, and test flakiness. If you see one, even if it is not caused by what you are working on right now, still get it fixed.
- On the change rails, fixing along the way is the propose rail's job: it folds such fixes into the change's tasks. The apply rail keeps to those tasks and routes anything else it finds through the raise gate.

## 3. Verify before you claim

Evidence over assertion. A task is done when a check proves it, not when the code looks right.

- Behavioral change ⇒ write the test first, run it, watch it fail, then make it pass. The failing run is the proof the test bites.
- Mark work done only with the evidence cited — the command you ran and what it showed. Never report "done" from reading the diff alone.
- Pick the check by change kind — run the exact command from the **Verification playbook** table below; where a row names a skill, the skill holds the commands.
- "Green" means no NEW failures versus the baseline, not a fully clean suite — main may already carry known red. Name the pre-existing failures so they aren't mistaken for yours.

### Verification playbook — change kind → exact command

| Change kind | Exact check to run |
| --- | --- |
| any, before the pull request | `sh scripts/project.sh gates`: the project's lint, typecheck and every test, the same call the pre-push hook makes. CI runs it with `--ci`, which leaves out the tests marked `blender` or `gpu`. |
| behaviour | Test first: write it, watch it fail, make it pass. One file: `nix develop --command uv run pytest tests/test_<name>.py`. All: `nix develop --command uv run pytest`. |
| types and signatures | `nix develop --command pyright` |
| lint and format | `nix develop --command ruff check src rebuild tests` and `nix develop --command ruff format --check src rebuild tests`; repair with `ruff check --fix` and `ruff format`. |
| Blender scripts | A pytest test that runs the script through `blender.run_script` and checks the files it wrote. `run_script` owns Blender's flags, so never build the command by hand; it raises `BlenderError` when the script fails. Mark the test `@pytest.mark.blender`; never skip it by looking for Blender on the machine. CI leaves it out, so its green says nothing about Blender. |
| meshes, textures, exported models | A pytest test on the output (loads again, triangle count, UVs, texture not blank), then render it with headless Blender to a PNG and look at the picture for holes, seams and flipped faces. A GLB also has to pass the Khronos validator through `tests/gltf.py`, without an error or a warning. |
| the rebuilt church (`rebuild/church/`) | `nix develop --command uv run python -m rebuild build --twice`, then the same with `check` and `page`. Look at every picture of the rebuild next to the scan's. The commands need the blueprint, which `rebuild/README.md` explains; CI has no scan, so its green says nothing about the church. |
| anything that uses the GPU | `nix develop --command uv run pytest -m gpu` on a machine with an NVIDIA GPU. Mark the test `@pytest.mark.gpu`, and `@pytest.mark.blender` as well if it runs Blender; never skip it by looking for a GPU on the machine. CI leaves it out, so its green says nothing about CUDA. |
| Python packages | `nix develop --command uv lock`, then `sh scripts/project.sh setup` and `sh scripts/project.sh gates` |
| `flake.nix`, `nix/` | `git add flake.nix flake.lock nix` (Nix only sees files git knows), then `sh scripts/project.sh setup` and `sh scripts/project.sh gates`, and both again with `--ci`. Blender must stay out of CI: `nix path-info --derivation -r .#devShells.x86_64-linux.ci \| grep -ci blender` prints 0, and the same for `default` prints more than 0. |

## 4. Debug systematically

Process over guessing. Find the root cause before you change a line.

- Reproduce first — a reliable repro is the entry fee.
- Form one hypothesis, instrument or bisect to confirm it, then fix the cause (not the symptom).
- Land a regression test that fails before the fix and passes after. No guess-patching.

## 5. Model tier routing

Route work to the tier its hardest step needs.

| Tier | Use for |
| --- | --- |
| Fable-class (reserve) | Never the default for any routine, explore included. Reserve for explicit per-session user opt-in on genuinely novel architecture forks that Opus visibly fumbles |
| Opus-class (judgment-heavy) | `/opsx:deepen`; architecture-shaping `/opsx:explore`; deep audits — explores run on Opus, not Fable |
| Opus-class at xhigh effort | The groups of a change's tasks that rebuild a building from its scan, run by `modeller`. It judges from pictures what a thing is and what the scan does not show. In the tower test of the `agent-rebuild` arc the run at `medium` left out a lightning conductor without saying so |
| Sonnet-class (rails-driven) | `/debug`; `/release`; gh-axi / chrome-devtools-axi driving |
| Opus-class at medium effort | `/opsx:apply`, `/opsx:archive` — apply implements a task list the proposal already fixed, and Opus at `medium` holds up on multistep coding; checking that the live specs still tell the truth needs enough judgment that `medium` is the floor for archive |
| Opus-class at high effort | `/opsx:propose` — proposal shaping decides the change's whole shape, its scope, and every task's Verify clause, so it runs at `high` |

Routing has two axes — model **and** effort — and both are pinned in the agent definition (`.claude/agents/*.md`), never at the call site: the `Agent` tool has a `model` override but no effort parameter, so effort can only come from frontmatter (or a `Workflow` script's `opts.effort`). Name the class (`opus`, `sonnet`), never a version such as `claude-opus-5-5`, so a new release needs no edit here. The agent definitions carry the routing:

- **`scout`** (`model: sonnet`, `effort: low`) — read-only codebase grounding, cited conclusions only. Every fan-out discovery read goes through it; never scout inline from the session model. The exception is `/opsx:deepen`, which has to judge what it reads and uses the built-in `Explore` on `opus`. **Depth is a third axis, and it *is* set at the call site** — the `Agent` tool has no field for it, so it rides in the prompt: `Depth: locate` (first confirmed hit, no hops), `Depth: n+1` (one hop past the answer — callee, caller, or override — reported even when it changes nothing), `Depth: bottom-out` (follow indirection, wrapper → impl → constant → config → default, to the layer that actually decides). State it on every scout call. Omit it and the scout answers at `n+1`, labels the answer provisional, and asks — a round trip you pay for forgetting. `locate` is the only level below the `n+1` floor and must be named explicitly.
- **`propose`** (Opus-class, high effort) — writes one change's plan in its worktree. The parent keeps the user dialogue and every GitHub issue write.
- **`apply`** (Opus-class, medium effort) — builds one change until every task is done. Background, so it stays warm for CI failures and review feedback.
- **`modeller`** (Opus-class, xhigh effort) — rebuilds a scanned building in Blender, one group of one change at a time: parts list, volumes, modelling scripts. Background, no other agents, no internet.
- **`archive`** (Opus-class, medium effort) — updates the live specs, archives the change on its branch and opens the pull request. The parent keeps the merge watch and the close-out.
- **`raise`** (Sonnet-class, medium effort) — judges one finding against the open backlog and returns a single verdict; never writes to GitHub.

**A group of tasks can name its owner.** Then only that owner does it: `apply` builds and ticks the groups without a named owner and its own, commits, reports and stays warm, and the parent gives each other group to the agent it names, or does it itself with the user. An unticked group of another owner is no unfinished work of `apply`. A session reads the agent definitions of the folder in which it was started, so one that is only on the change's branch has to be made available first: the user types `/add-dir <worktree>` or starts a session with `claude --add-dir <worktree>`. The parent then looks whether the agent is offered and that `CLAUDE_CODE_EFFORT_LEVEL` is not set, because it would override the definition. If the agent is not offered, ask the user; never put an unspecific agent in its place.

Anything spawned without a definition (built-in `Explore`, `general-purpose`) still inherits session effort and needs an explicit `model:` on the call.

If a session on a lower tier hits an Opus-tier task, say so and stop rather than improvising.

## Arcs

An effort that takes more than one change is an arc. Before opening, planning or building one, read "Building an arc" in `docs/arcs/README.md`. In short: settle the whole structure in one map first, land the skeleton as one change, hold one design sitting per system, then fill in. When the map turns out wrong, stop and amend the map; never work around it in one change.

## Change lifecycle

- A change goes through `/opsx:propose`, `/opsx:apply` and `/opsx:archive`, never through OpenSpec's `openspec-*` skills on their own: those skip the issue, the worktree and the completeness checks. The contract is `openspec/specs/meta-change-lifecycle`.
- **Exception: a change to docs or code comments only** skips those three. It still gets an issue, a treehouse worktree (`treehouse get --lease -b docs/<name>`) and a pull request, whose body says `Closes #NN`; return the worktree after the merge. Specs, prompts, configuration and anything that runs are not docs: they take the full route.
- Every GitHub issue is created through `/opsx:raise`, never with `gh issue create` or on GitHub's website.
- Every change lives in a treehouse worktree. `node scripts/change.mjs start <name>` leases it, `list` finds it, `finish <name>` returns it. Never use `git worktree` directly.
- One pull request lands the code, the live specs and the archived change. Open it only with `node scripts/change.mjs pr`, which refuses unfinished work. Its title is `<type>(<scope>): land <change-name>`.
- A change's pull request says `Tracking issue: #NN` and never uses GitHub closing keywords (`Closes`/`Fixes`/`Resolves`) on it: `finish` closes the issue and posts the report after the merge.
- Work-in-flight tracking: `docs/HANDOFF.md` is the single entrypoint — it owns the live cross-cutting index (current posture, next-up sequencing, one line per open arc) and links every active effort; its sibling `docs/CLOSED.md` lists closed arcs and dropped topics (dated bullets, newest first, append-only). A finished change is recorded by its entry in `openspec/changes/archive/` alone. Per-effort records — status, pinned map, exploration — live one directory per effort under `docs/arcs/open/<name>/` (`docs/arcs/closed/<date>-<name>/` once closed); durable normative docs live in `docs/architecture/`; `docs/reports/` holds only inert one-off reference, and generated cadence output (`meta-docs-organization`). Update `docs/HANDOFF.md` only for sequencing changes and effort open/close events; per-effort working state updates the effort's own `arc.md`.
