# rebuild-surroundings Specification

## Purpose

Defines the ground around a rebuilt building: how it meets the building, where it ends, and which things stand on it. It exists because a scan ends somewhere, and a rebuild must neither make up what lies beyond nor show things that the scan cut in half.

## Requirements

### Requirement: The ground reaches the building
The ground SHALL run in under every outer wall, stair and platform of the building without a gap, and SHALL NOT come up inside it. Under the leaves of a side door it SHALL end at most 2 cm below them and SHALL NOT cover them.

#### Scenario: Along the walls
- **WHEN** the heights of ground and wall are compared every 10 cm along the foot of the church
- **THEN** the wall goes on below the ground everywhere by at least 5 cm

#### Scenario: A rear door
- **WHEN** the ground before a rear side door is built 10 cm too low
- **THEN** the project's test of the real church fails and names the door

### Requirement: The ground ends cleanly where the scan ends
The ground SHALL end at recorded straight lines along the border of the scanned ground. Its side SHALL go straight down to the same depth everywhere. Nothing SHALL be built outside. At most 15 % of the ground inside SHALL have fewer than 20 points of the scan in a square of 20 cm.

#### Scenario: A calm edge
- **WHEN** the heights along the edge of the church's ground are compared
- **THEN** they change by at most 30 cm on one metre, and the side is 40 cm high within 1 cm at every place

#### Scenario: Ground that nobody scanned
- **WHEN** a corner of the edge lies one metre outside of what the scan shows
- **THEN** `rebuild heights` names the corner and its distance from the nearest scanned ground

### Requirement: What the edge cuts off is left out
A tree, shrub, kerb, stair or railing of which the scan shows only a part because it ends there SHALL be left out as a whole and SHALL stay on the parts list with the reason. A surface SHALL end at the edge instead. A thing that something else hides SHALL count as whole.

#### Scenario: A kerb that runs out of the scan
- **WHEN** the church is built
- **THEN** no kerb stands at the street or around the lawns, and the list names each as left out, with what shows that it is cut off

#### Scenario: Trees and shrubs
- **WHEN** the church is built
- **THEN** neither tree nor shrub stands beside it, and the list says who decided that

### Requirement: Left-out things leave whole ground
Ground that a left-out thing hides SHALL be filled in from what lies beside it, without a hole or a mound, and the notes of the parts list SHALL name the places that were filled in. The place of a left-out thing on the parts list SHALL NOT hold ground or a part of the building that the scan shows.

#### Scenario: Below a shrub
- **WHEN** the heights of the ground are measured where a left-out shrub stands
- **THEN** each place where the scan has enough points of the ground has a height

### Requirement: Grass does not hide a wrong ground
Blades of grass SHALL be marked *invented*, SHALL stand at most 6 cm above the soil, and SHALL be measured at the soil and not at the blades.

#### Scenario: A lawn at the wrong height
- **WHEN** a lawn with its grass is built 10 cm too low
- **THEN** the check fails and names the lawn
