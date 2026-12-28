# Spec Delta

## ADDED Requirements

### Requirement: Heights of the ground can be measured
One command SHALL measure the ground in a box as a table of heights at a given spacing, from the scan's points without those of left-out things. A place without enough points SHALL stay empty in the table and SHALL NOT be guessed. The table SHALL be a readable text file for git.

#### Scenario: A slope
- **WHEN** the heights of a slope of known shape are measured every half metre
- **THEN** each lies within 5 mm of it

#### Scenario: Under a car
- **WHEN** a left-out thing stands on the ground and hides it
- **THEN** the places below it are empty, and those beside it are not raised

#### Scenario: A leftover at the border
- **WHEN** one place at the border of the scan has points 30 cm above the ground beside it
- **THEN** that place is empty in the table, and the ground has no mound there

#### Scenario: Grass
- **WHEN** the points of a place scatter over 6 cm because grass grows there
- **THEN** the table has the middle of their heights, and the command names the scatter
