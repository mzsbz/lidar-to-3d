# Spec Delta

## Purpose

Defines what stands around a rebuilt building: the captured ground, new plants, and invented land up to the horizon. It exists because most of what a film camera sees around the building was never scanned, and that must neither pass for measured nor hide the building.

## ADDED Requirements

### Requirement: The ground reaches the building
The ground SHALL run in under every outer wall, stair and platform of the building without a gap, and SHALL NOT come up inside it. Under the leaves of a side door it SHALL end at most 2 cm below them and SHALL NOT cover them.

#### Scenario: Along the walls
- **WHEN** the heights of ground and wall are compared every 10 cm along the foot of the church
- **THEN** the wall goes on below the ground everywhere by at least 5 cm

#### Scenario: A rear door
- **WHEN** the ground before a rear side door is built 10 cm too low
- **THEN** the project's test of the real church fails and names the door

### Requirement: No picture shows an end of the ground
From every film camera the ground SHALL go on to the horizon. A ray that points more than 3 degrees below level SHALL meet a surface.

#### Scenario: All film cameras
- **WHEN** rays are sent through the pictures of all film cameras
- **THEN** none that points more than 3 degrees below level leaves the scene

#### Scenario: The land ends too early
- **WHEN** the invented land ends 60 m from the church
- **THEN** the check fails, and the report names a film camera that sees the end

### Requirement: What lies beyond the scan is marked and kept apart
Ground and plants beyond the scan SHALL be marked *invented* and stand in a part of the church file of their own that can be switched off. The build SHALL refuse any other mark there. They SHALL NOT count in any distance or in the check of closed rooms, and SHALL NOT appear in the pictures that compare the rebuild with the scan.

#### Scenario: Called seen
- **WHEN** a region hands over land beyond the scan as *seen*
- **THEN** the build stops, and the message names the part

#### Scenario: The same distances
- **WHEN** the church is checked with and without what lies beyond the scan
- **THEN** all distances, thin surfaces and closed rooms are the same

#### Scenario: A comparison picture
- **WHEN** the front is drawn for the comparison with the scan, and far trees stand between it and the camera
- **THEN** the picture does not show them

### Requirement: Invented land is neutral
What lies beyond the scan SHALL be ground, a street, and plants of no particular place. It SHALL hold no building and no other thing that somebody could take for a real one of the town. Nothing in it SHALL throw a shadow on the building in the late afternoon light.

#### Scenario: Shadows
- **WHEN** the height of each far tree is compared with its distance from the church towards the sun
- **THEN** its shadow ends before the church

### Requirement: New trees hide no more than the scanned ones
A building SHALL be able to record for each film camera how much of the building the scanned trees hide. The check SHALL measure the same for the new trees, their leaves included, and SHALL fail when one hides more than one hundredth of the building above that.

#### Scenario: The main picture
- **WHEN** the church is seen from the main camera
- **THEN** the trees hide at most 15.1 % of it, and at most 4 % of front and towers

#### Scenario: A tree in the way
- **WHEN** the tree at the right front stands 4 m further left
- **THEN** the check fails, and the report names the camera and both shares

### Requirement: New trees stand where trees stood
Each new tree and shrub SHALL be marked *invented* and SHALL stand within the tolerance of its entry where the scan shows one, with a crown of that size.

#### Scenario: The tree at the right front
- **WHEN** the new tree is compared with its place on the parts list
- **THEN** its middle and its size lie within the tolerance of the entry

### Requirement: A plant grows from its numbers
A tree or shrub SHALL be grown from recorded numbers and a seed: foot, fork, crown, thickness of the trunk and kind. No branch SHALL float, none SHALL be thicker than the one it grows from, and no twig SHALL leave the crown by more than its own length.

#### Scenario: Two trees of one kind
- **WHEN** two trees of one kind are grown from different numbers
- **THEN** their branches differ, and both keep all three rules

#### Scenario: A crown that cannot be reached
- **WHEN** a crown lies below the fork of its trunk
- **THEN** the build stops, and the message names the tree

### Requirement: Grass stands up where a camera comes near
Lawns, bank and the land beside them SHALL carry tufts of single blades within 18 m of a film camera wherever that camera sees them. Farther away their number SHALL fall to none without a visible line.

#### Scenario: The camera on the right side
- **WHEN** the lawn is drawn from the film camera of the right side
- **THEN** tufts stand in its foreground, and from 30 m on there are none
