# Spec Delta

## ADDED Requirements

### Requirement: The working cloud records the detail
Ingest SHALL record in the working cloud the width of the cubes it was thinned to, exactly and not as printed. It SHALL do so also when the scan is coarser than the cubes.

#### Scenario: Default detail
- **WHEN** the longest side of the used points is 125 m
- **THEN** the working cloud records 0.03125

#### Scenario: Detail given
- **WHEN** the user passes `--detail 0.05`
- **THEN** the working cloud records 0.05
