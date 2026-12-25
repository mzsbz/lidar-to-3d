# infra-ci-workflows Specification

## Purpose

Defines what the repo's GitHub Actions workflow set guarantees: every workflow runs on pull requests only, so a change is tested once and a push to `main` starts no run; the repo-convention rail scripts (`scripts/check-tasks-verify.mjs`, `scripts/check-spec-purpose.mjs`, `scripts/check-arc-status.mjs`) run on every pull request, with no path filter and no dependency install, and again in the pre-push hook, which is the gate a direct push to `main` passes through; the heavy `build-test` job (the project's install, lint, type check, and the tests that need neither Blender nor a GPU) is path-filtered away from documentation and planning paths; the local gates run every test, and are the only place the ones that need Blender or a GPU run; and the two workflows together guarantee every pull request carries at least one check, so the merge watch never reports a pull request without checks.

## Requirements

### Requirement: Repo-convention rails run unconditionally
The repository SHALL carry a GitHub Actions workflow (`.github/workflows/rails.yml`) that runs the three repo-convention rail scripts — `scripts/check-tasks-verify.mjs`, `scripts/check-spec-purpose.mjs` and `scripts/check-arc-status.mjs` — on every pull request event, with **no** `paths` or `paths-ignore` filter on its trigger.

#### Scenario: Docs-only pull request still runs the rails
- **WHEN** a pull request changes only files under `docs/` or `openspec/`
- **THEN** the rails workflow runs and all three rail scripts execute
- **AND** the pull request reports at least one completed check

#### Scenario: Rails guard the paths the heavy job filters out
- **WHEN** a pull request adds an unchecked task without a `Verify:` clause under `openspec/changes/<name>/tasks.md`
- **THEN** the rails workflow fails
- **AND** the failure occurs even though that path is excluded from the build/test workflow

### Requirement: The rails workflow installs nothing
The rails workflow SHALL NOT install project dependencies: all three scripts depend only on Node built-ins (`node:fs`, `node:path`, `node:url`), so the job is checkout, setup-node, and run.

#### Scenario: Rails workflow installs no dependencies
- **WHEN** the rails workflow runs
- **THEN** it performs no dependency-install step (no `npm ci` or equivalent)

### Requirement: Only the rails workflow runs the rail scripts
No other workflow SHALL run the rail scripts. The heavy `build-test` job ignores `openspec/**` and `docs/**`, the only trees the scripts read, so a spec-only pull request would never be checked there. Every pull request that does run `build-test` also runs the rails workflow.

#### Scenario: A spec-only pull request with a placeholder Purpose fails the rails
- **WHEN** a pull request changes only files under `openspec/specs/` and leaves a `## Purpose` section missing or holding the scaffolder placeholder
- **THEN** the rails workflow fails on `scripts/check-spec-purpose.mjs`
- **AND** the build/test workflow does not run at all, because its `paths-ignore` excludes `openspec/**`

### Requirement: The build/test job is path-filtered to code-bearing changes
The heavy `build-test` job (`.github/workflows/ci.yml`) SHALL declare `paths-ignore` on its `pull_request` trigger, its only trigger, excluding documentation and planning paths — exactly `docs/**`, `openspec/**`, `.claude/**`, and `*.md` (root-level markdown only; GitHub's `*` does not match `/`). No path SHALL appear in `paths-ignore` if any test or build step reads it as an input.

#### Scenario: Docs-only pull request skips the heavy job
- **WHEN** a pull request touches only `docs/**` and/or `openspec/**`
- **THEN** the `build-test` job does not run for it
- **AND** the rails workflow does run for it

#### Scenario: Code change runs the build/test job
- **WHEN** a pull request changes any file outside the ignored paths (including `.github/**`)
- **THEN** the `build-test` job runs in full alongside the rails workflow

### Requirement: The build/test job runs the code checks
The `build-test` job SHALL install and check the project through `sh scripts/project.sh setup --ci` and `sh scripts/project.sh gates --ci`. With `--ci` the gates SHALL run the same lint, format, type and test commands as without it, each defined once, leaving out only the tests marked as needing Blender or a GPU. The job's other steps are project-specific.

#### Scenario: CI runs the code checks
- **WHEN** the `build-test` job runs
- **THEN** it calls `sh scripts/project.sh setup --ci`, then `sh scripts/project.sh gates --ci`
- **AND** the lint, the format check, the type check and the unmarked tests run

#### Scenario: The option is misspelled
- **WHEN** `scripts/project.sh` gets a second argument other than `--ci`
- **THEN** it prints its usage and exits 2 without running a check

### Requirement: CI does not fetch Blender
The environment that `scripts/project.sh` enters with `--ci` SHALL NOT contain Blender, neither as a tool nor as anything it is built from, so a CI run never downloads or builds it.

#### Scenario: The CI environment is inspected
- **WHEN** everything the CI environment is built from is listed
- **THEN** nothing in the list is Blender or its source archive
- **AND** the same listing for the default environment does name Blender

### Requirement: Local gates run every test
`sh scripts/project.sh gates` without `--ci`, the call the pre-push hook makes, SHALL run every test, including those that need Blender or a GPU. A machine that lacks either SHALL see those tests fail, not skipped.

#### Scenario: Gates on a machine with Blender and a GPU
- **WHEN** `sh scripts/project.sh gates` runs there
- **THEN** every test runs, with none skipped or left out

#### Scenario: Gates where no GPU is usable
- **WHEN** `sh scripts/project.sh gates` runs where no GPU can be used
- **THEN** the GPU tests fail and the gates exit non-zero

### Requirement: Only a marker keeps a test out of CI
A test that needs Blender or a GPU SHALL carry the marker for each one it needs, and that marker SHALL be the only thing that keeps it out of CI. A test SHALL NOT skip itself after looking for Blender or a GPU on the machine, because it would then be skipped unnoticed.

#### Scenario: A new test forgets its marker
- **WHEN** a test that needs Blender or a GPU has no marker and CI runs
- **THEN** the test runs in CI and fails there, because CI has neither

#### Scenario: A marker is misspelled
- **WHEN** a test carries a marker that is not registered
- **THEN** the test run stops with an error, both locally and in CI

### Requirement: Every pull request carries at least one check
The workflow set SHALL guarantee that every pull request produces at least one GitHub check run, regardless of which paths it touches.

#### Scenario: No pull request reaches the zero-checks state
- **WHEN** a pull request is opened touching only paths ignored by every path-filtered workflow
- **THEN** the unfiltered rails workflow still produces a check
- **AND** the merge watch finds a check to wait for rather than printing `CHECKS_MISSING`

### Requirement: A change is tested once, on its pull request
Every GitHub Actions workflow in the repository SHALL trigger on `pull_request` only. No workflow SHALL carry a `push` trigger, so a merge to `main` and a direct push to `main` start no workflow run. A `pull_request` run tests the branch merged with `main` as it stood when the run started, and that run is the change's one CI test.

#### Scenario: A merge to main starts no workflow run
- **WHEN** a pull request is squash-merged to `main`
- **THEN** no workflow run starts for the resulting `main` commit

### Requirement: The pre-push hook gates every push
Every push, including a direct push to `main`, SHALL be gated by the pre-push hook (`.githooks/pre-push`). Besides lint, the typecheck and the test suite, the hook SHALL run the three repo-convention rail scripts, so a direct push to `main` that edits only docs, specs, arc records or change artifacts is still checked by them.

#### Scenario: A direct push to main is gated by the hook
- **WHEN** a commit is pushed directly to `main` with the hook installed
- **THEN** the hook runs the three rail scripts before the push proceeds
- **AND** a rail failure, such as a malformed `arc.md` header or a placeholder spec Purpose, refuses the push

### Requirement: Three gaps in CI coverage are accepted
A direct push to `main` skips any CI step the pre-push hook does not also run. A merge after which `main` has moved since the pull request's last run is not re-tested. The tests that need Blender or a GPU never run in CI, so only the local gates check them. All three gaps are accepted. A project that cannot accept the second SHALL close it with a merge queue or a required up-to-date branch, not with a `push` trigger.

#### Scenario: Main moved since the pull request's last run
- **WHEN** a pull request is merged after `main` has moved since its last run
- **THEN** the merge is not re-tested
- **AND** the next pull request's run tests against the new `main`

#### Scenario: A change breaks a Blender script
- **WHEN** a pull request breaks something only a test marked as needing Blender covers
- **THEN** CI passes
- **AND** the local gates, which the pre-push hook runs, fail

### Requirement: The gates cover the rebuild folder
The lint, format, type and test checks of `sh scripts/project.sh gates` SHALL cover `rebuild/` as they cover `src/`, with and without `--ci`. The installed package SHALL NOT contain it.

#### Scenario: A mistake in the rebuild folder
- **WHEN** a file in `rebuild/` has an unused import or a wrong type
- **THEN** the gates fail, with and without `--ci`

#### Scenario: The package
- **WHEN** the package is built
- **THEN** it contains no file of `rebuild/`
