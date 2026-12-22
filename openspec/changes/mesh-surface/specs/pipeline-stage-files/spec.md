# Spec Delta

## MODIFIED Requirements

### Requirement: Working cloud
The working cloud SHALL be a binary PLY file with at least one point, each with a single-precision x, y and z, the shift, and the detail: the width in metres of the cubes it was thinned to, in double precision. It SHALL have no colours.

#### Scenario: Ordinary viewer
- **WHEN** a working cloud is opened in a program that reads PLY
- **THEN** its points are shown, because the shift and the detail are in comments such programs ignore

#### Scenario: The detail survives
- **WHEN** a working cloud is written with the detail 0.018232475
- **THEN** reading it gives exactly that number

#### Scenario: No usable detail
- **WHEN** a stage reads the detail of a working cloud that has none, or one that is not a finite number above zero
- **THEN** it fails and names the file
