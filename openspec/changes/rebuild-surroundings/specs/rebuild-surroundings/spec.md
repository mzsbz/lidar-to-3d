# Spec Delta

## Purpose

Defines the ground around a rebuilt building: how it meets the building, where it ends, and which things stand on it. It exists because a scan ends somewhere, and a rebuild must neither make up what lies beyond nor show things that the scan cut in half.

## ADDED Requirements

### Requirement: The ground reaches the building
The ground SHALL run in under every outer wall, stair and platform of the building without a gap, and SHALL NOT come up inside it. Under the leaves of a side door it SHALL end at most 2 cm below them and SHALL NOT cover them.

#### Scenario: Along the walls
- **WHEN** the heights of ground and wall are compared every 10 cm along the foot of the church
- **THEN** the wall goes on below the ground everywhere by at least 5 cm

#### Scenario: A rear door
- **WHEN** the ground before a rear side door is built 10 cm too low
- **THEN** the project's test of the real church fails and names the door

### Requirement: The ground ends cleanly where the scan ends
The ground SHALL end at recorded straight lines along the border of the scanned ground. Its side SHALL go straight down to the same depth everywhere. Nothing SHALL be built outside but leaves, by at most 30 cm. At most 15 % of the ground inside SHALL have fewer than 20 points of the scan in a square of 20 cm.

#### Scenario: A calm edge
- **WHEN** the heights along the edge of the church's ground are compared
- **THEN** they change by at most 30 cm on one metre, and the side is 40 cm high within 1 cm at every place

#### Scenario: Ground that nobody scanned
- **WHEN** a corner of the edge lies one metre outside of what the scan shows
- **THEN** `rebuild heights` names the corner and its distance from the nearest scanned ground

### Requirement: What the edge cuts off is left out
A tree, shrub, kerb, stair or railing of which the scan shows only a part because it ends there SHALL be left out as a whole and SHALL stay on the parts list with the reason. A surface SHALL end at the edge instead. A thing that something else hides SHALL count as whole.

#### Scenario: Cut and whole trees
- **WHEN** the church is built
- **THEN** two new trees stand beside it, and the list names the other five as left out, each with what shows that it is cut off

### Requirement: New plants stand where plants stood
Each new tree and shrub SHALL be marked *invented* and SHALL stand within the tolerance of its entry where the scan shows one, with a crown of that size.

#### Scenario: A tree in the wrong place
- **WHEN** the tree in the middle of the right side stands 2 m further left
- **THEN** the check fails and names its entry

### Requirement: A plant grows from its numbers
A tree or shrub SHALL be grown from recorded numbers and a seed: foot, fork, crown, thickness of the trunk and kind. No branch SHALL float, none SHALL be thicker than the one it grows from, and no twig SHALL leave the crown by more than its own length.

#### Scenario: Two trees of one kind
- **WHEN** two trees of one kind are grown from different numbers
- **THEN** their branches differ, and both keep all three rules

#### Scenario: A crown that cannot be reached
- **WHEN** a crown lies below the fork of its trunk
- **THEN** the build stops, and the message names the tree
