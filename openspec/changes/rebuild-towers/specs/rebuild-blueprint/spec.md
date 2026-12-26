# Spec Delta

## ADDED Requirements

### Requirement: The scan's own points can be drawn
The command that draws a view of the scan SHALL be able to draw it from the scan's points instead of its mesh. Each point has its own colour, and of several points behind each other the nearest one SHALL be shown.

#### Scenario: A wire that the mesh does not have
- **WHEN** the scan has points on a thin wire in front of a wall, its mesh has no wire, and both views of that place are drawn
- **THEN** the wire is visible in the view of the points and not in the view of the mesh

#### Scenario: Something behind the wall
- **WHEN** points of another colour lie behind the points of a wall
- **THEN** the view shows only the colour of the wall there

#### Scenario: The same place as in the mesh
- **WHEN** a corner of a house is drawn from the points and from the mesh, with the same box and scale
- **THEN** both pictures have the same size, and the corner lies within 1 cm of the same place

### Requirement: A place without points is not taken for a surface
In a view of the scan's points a place without any point SHALL have one fixed colour that no wall of a building has, so that a gap is not mistaken for something white, grey or black.

#### Scenario: The shadow of an iron
- **WHEN** a white wall has an upright strip without points, because an iron stood between it and the scanner
- **THEN** the strip has the colour for places without points

### Requirement: A view of points refuses what it cannot draw
The command SHALL refuse a view of points of the rebuild, or in plain grey, and SHALL say why. It SHALL write no picture then.

#### Scenario: Points of the rebuild
- **WHEN** a view of the rebuild's points is asked for
- **THEN** the command stops, and the message says that only the scan has points

#### Scenario: Points in grey
- **WHEN** a view of the scan's points in plain grey is asked for
- **THEN** the command stops, and the message says that points have no light of their own
