# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: Two gaps in CI coverage are accepted`
- TO: `### Requirement: Three gaps in CI coverage are accepted`

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: The build/test job runs the project's own checks
**Reason**: CI no longer runs everything a local push runs, so the requirement and its scenario "CI runs what a local push runs" are no longer true.
**Migration**: "The build/test job runs the code checks" and "Local gates run every test" replace it.

## ADDED Requirements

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
