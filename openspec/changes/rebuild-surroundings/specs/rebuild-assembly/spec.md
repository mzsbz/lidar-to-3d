# Spec Delta

## ADDED Requirements

### Requirement: Things that repeat are kept once
A region SHALL be able to hand over one part made of many copies of a few templates, each copy with its place, turn and size. The church file and its record SHALL hold each template once and the places of its copies. The build SHALL say how many triangles the church has without copies, in templates, and with all copies.

#### Scenario: A tree
- **WHEN** a region hands over 6,000 copies of four twigs with 200 triangles each
- **THEN** the record holds 800 triangles and 6,000 places, and the build names 1.2 million triangles with copies

#### Scenario: A template that nobody uses
- **WHEN** a template has no copy
- **THEN** the build stops, and the message names it

### Requirement: Copies are placed and not measured
The check SHALL use the copies of a part for its place and size on the parts list. It SHALL NOT use them as a surface to which points of the scan are measured. A part with copies SHALL be *invented*, and the build SHALL refuse any other mark.

#### Scenario: Leaves near the scan's points
- **WHEN** leaves of a new tree lie 1 cm from points of the scan whose wall was not built
- **THEN** the distance of these points is the one to the nearest surface that is no copy

#### Scenario: A crown that is too small
- **WHEN** only the leaves of a tree reach the size of its place
- **THEN** the entry passes, and it fails when half of them are left out on one side

### Requirement: A second build has the same copies
The comparison of two builds SHALL include the templates and the place, turn, size and template of every copy.

#### Scenario: A blade that follows the clock
- **WHEN** the turns of the grass tufts differ from run to run
- **THEN** the comparison fails and names the part with the tufts
