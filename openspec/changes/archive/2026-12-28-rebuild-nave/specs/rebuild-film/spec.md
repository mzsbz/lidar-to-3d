# Spec Delta

## MODIFIED Requirements

### Requirement: Film cameras are recorded
A building SHALL be able to record film cameras in git, each with its place, what it looks at, its lens and the size of its picture. The church SHALL have nine, 16 to 9.

#### Scenario: The church
- **WHEN** the film pictures of the church are drawn
- **THEN** there is one for each of its nine film cameras, 16 to 9

#### Scenario: A building without film cameras
- **WHEN** film pictures are asked for and the building records no film camera
- **THEN** the command refuses, and the message names the file and what to add

## ADDED Requirements

### Requirement: The film cameras show every side
Together the film cameras of the church SHALL show both long sides, both rear corners and the roofs, so that every side can be judged in the light of the film.

#### Scenario: Behind the church
- **WHEN** the pictures of the left side and of both rear corners are drawn
- **THEN** each long side fills at least a quarter of one picture, and the rear wing at least a tenth of each picture of a rear corner
