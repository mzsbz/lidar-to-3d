# meta-repo-hygiene Specification

## Purpose

Codifies two standing hygiene conventions. **Declare dependencies where used:** every package SHALL declare, in its own manifest, every dependency it imports directly, rather than relying on another package's declaration to bring it in — an undeclared dependency resolves today only because of the current dependency tree's shape, and breaks silently the moment that shape changes (a sibling drops it, the lockfile is regenerated, or the workspace is split apart). **Retire one-off scripts with their change:** a script written to serve a single change is deleted when that change archives, unless it is promoted to the standing harness inventory. Both make a tribal habit into a reviewable requirement, in the same spirit as `meta-spec-format`.

## Requirements

### Requirement: Workspace dependency declarations reflect actual usage
Every package manifest in the repository (`package.json`, `pyproject.toml`, `Cargo.toml` or the like), the root one included, SHALL declare every dependency that package imports directly — even when the import would otherwise resolve through another package's declaration. In a single-package repository the one manifest declares everything the repository imports directly.

#### Scenario: Test-only tool used across workspaces
- **WHEN** several packages each import the test runner in their tests but none declares it in its own manifest
- **THEN** each package's manifest SHALL declare it as a development dependency, at the version the lockfile already resolves

### Requirement: A dependency is declared for how it is used
A dependency used only by tests SHALL be declared as a development dependency. One used by non-test code, including standalone scripts run from the repository root, SHALL be declared as a runtime dependency.

#### Scenario: Root-level script dependency
- **WHEN** a script run from the repo root (`scripts/*`) imports a dependency that the root manifest does not declare
- **THEN** the root manifest SHALL declare it as a runtime dependency, at the version the lockfile already resolves

### Requirement: One-off scripts are deleted once their change archives
A script under `scripts/` written for a single change SHALL be deleted once that change is landed and its OpenSpec change directory archived.

#### Scenario: One-off script whose change has archived
- **WHEN** a change-scoped script exists under `scripts/`, its change is landed and archived under `openspec/changes/archive/`, and its only inbound references are provenance records of its own past output or precedent doc-comments in sibling scripts
- **THEN** the hygiene sweep SHALL flag it actionable and the scaffolded hygiene change SHALL delete it

### Requirement: Mentions of a one-off script do not keep it
Provenance records under `docs/reports/` (run manifests, hand-read write-ups) that name a deleted script are historical records and SHALL NOT block its deletion. Source doc-comments that cite the script by filename SHALL be reworded to describe the mirrored behavior without naming the deleted file.

#### Scenario: A doc-comment names the script
- **WHEN** a one-off script is due for deletion and a source doc-comment cites it by filename
- **THEN** the comment is reworded to describe the behavior, and the script is deleted

### Requirement: Reused scripts are listed in the harness inventory
A script intended for reuse across changes SHALL be listed in `scripts/README.md`'s harness inventory. Inventory membership is what distinguishes a standing harness from a stale one-off.

#### Scenario: Reused harness missing from the inventory
- **WHEN** a script has been re-run for multiple distinct, already-archived changes and is absent from `scripts/README.md`'s harness inventory
- **THEN** the script SHALL be kept and added to the inventory rather than deleted, so subsequent sweeps recognize it as a standing harness
