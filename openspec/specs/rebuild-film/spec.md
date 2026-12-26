# rebuild-film Specification

## Purpose

Defines the pictures on which the look of a rebuild is judged: two fixed lights and a set of film cameras, apart from the pictures that compare it with the scan.

## Requirements

### Requirement: Film cameras are recorded
A building SHALL be able to record film cameras in git, each with its place, what it looks at, its lens and the size of its picture. The church SHALL have six, 16 to 9.

#### Scenario: The church
- **WHEN** the film pictures of the church are drawn
- **THEN** there is one for each of its six film cameras, 16 to 9

#### Scenario: A building without film cameras
- **WHEN** film pictures are asked for and the building records no film camera
- **THEN** the command refuses, and the message names the file and what to add

### Requirement: Late afternoon light
Film pictures SHALL be drawn in the light of a late afternoon: a low, warm sun from the front right with a visible sky.

#### Scenario: The lit sides
- **WHEN** a plain white house is drawn in this light
- **THEN** its right side is brighter than its left one and redder than in the overcast light

#### Scenario: A red wall and a white one
- **WHEN** a house of red plaster and a white one are drawn in this light
- **THEN** the lit red wall is deeper in colour than in the overcast light and hardly brighter, and the white wall stays light

### Requirement: Overcast light
Film pictures and samples SHALL also be drawn in an overcast light that does not tint, so that colours can be judged.

#### Scenario: A grey card
- **WHEN** a plain grey surface is drawn in the overcast light
- **THEN** red, green and blue differ by at most 2 of 255

### Requirement: One picture at a time
The command SHALL draw all film pictures or only the cameras and the light that are asked for.

#### Scenario: One camera in one light
- **WHEN** one camera and the overcast light are asked for
- **THEN** exactly that picture is drawn, and the others are unchanged

### Requirement: Comparison pictures stay as they are
The cameras and the light of the pictures that compare the rebuild with the scan SHALL NOT depend on the film cameras and their light.

#### Scenario: Both kinds in one run
- **WHEN** a comparison picture is drawn after a film picture in the same run
- **THEN** it equals the one that is drawn alone, exactly when the processor computes both. When a GPU does, fewer than 1 in 10,000 of its values differ, and by no more than 1 of 255
