# Spec Delta

## ADDED Requirements

### Requirement: The gates cover the rebuild folder
The lint, format, type and test checks of `sh scripts/project.sh gates` SHALL cover `rebuild/` as they cover `src/`, with and without `--ci`. The installed package SHALL NOT contain it.

#### Scenario: A mistake in the rebuild folder
- **WHEN** a file in `rebuild/` has an unused import or a wrong type
- **THEN** the gates fail, with and without `--ci`

#### Scenario: The package
- **WHEN** the package is built
- **THEN** it contains no file of `rebuild/`
