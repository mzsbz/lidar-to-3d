# Spec Delta

## ADDED Requirements

### Requirement: A tiled roof can follow an uneven surface
The builder of tiled roofs SHALL let the caller give heights over a slope, and the mean surface of the tiles SHALL follow them within 5 mm. The columns SHALL still run straight down the slope and the courses straight across it, seen from above. Without heights the slope SHALL be flat.

#### Scenario: A sagging slope
- **WHEN** a slope is asked for that sinks by 10 cm in its middle and is flat at its edges
- **THEN** the mean surface of the tiles is 10 cm lower in the middle, within 5 mm, its edges have not moved, and the slope is a closed body

#### Scenario: Nothing is said
- **WHEN** a slope is asked for without heights
- **THEN** all its tiles lie around one plane

#### Scenario: Heights that do not cover the slope
- **WHEN** the heights end before the slope does
- **THEN** the build stops, and the message names the side

### Requirement: Single tiles can differ
The builder of tiled roofs SHALL let the caller name places whose tiles are lighter or darker than the others. All other tiles SHALL stay as they are.

#### Scenario: One light tile
- **WHEN** a roof is asked for with one light place
- **THEN** in its picture the tile there is lighter than the eight around it, and every other tile is the same as without it

#### Scenario: A place beside the roof
- **WHEN** a light place lies outside the slope
- **THEN** the build stops, and the message names the place
