# Spec Delta

## ADDED Requirements

### Requirement: Relief that the scan cannot show is measured at its mean surface
A part whose surface has a relief finer than the scan resolves, such as the waves of roof tiles, SHALL be able to state its mean surface. The check SHALL then measure its distance and its thin surfaces against the mean surface. The pictures, the parts list and the church file SHALL keep the part as it is built.

#### Scenario: Waves around the right surface
- **WHEN** a roof of tiles with waves 4 cm high states its mean surface, and the scan's points lie on that surface
- **THEN** the roof's median is below 1 mm, and the church file has the waves

#### Scenario: A roof in the wrong place
- **WHEN** the same roof is built 3 cm too low
- **THEN** its median is 3 cm and it fails

#### Scenario: A part without waves
- **WHEN** a part states no mean surface
- **THEN** it is measured as it is built

### Requirement: A stated mean surface has to fit its part
The build SHALL stop when a place of a part lies more than 6 cm away from the mean surface that it states, or when the mean surface leaves out a place of the part, and the message SHALL name the part.

#### Scenario: A mean surface that lies elsewhere
- **WHEN** a part is built 10 cm above the mean surface that it states
- **THEN** the build stops, and the message names the part and the distance

#### Scenario: Half a mean surface
- **WHEN** a mean surface covers only one half of its roof
- **THEN** the build stops, and the message names the part

### Requirement: A closed room is closed
A building SHALL be able to record rooms, each with a region. The check SHALL fail a room of a modelled region when light from the open sky or from the side can fall into it past all parts, and SHALL name the room and the place of the hole. Panes and leaves count as closed. A room of a region that shows rough shapes SHALL be measured and not judged.

#### Scenario: A hole in the roof
- **WHEN** the roof above a recorded room has a hole of 10 by 10 cm
- **THEN** the check fails, and the report names the room and a place within 20 cm of the hole

#### Scenario: A closed house
- **WHEN** walls and roof of a room meet everywhere and its window has a pane
- **THEN** the room passes

#### Scenario: A gap between wall and roof
- **WHEN** the roof of a hall 6 m wide and 7 m long ends 2 cm above the wall along 1 m
- **THEN** the check fails, and the report names a place at that wall

#### Scenario: A building without rooms
- **WHEN** a building records no room
- **THEN** the check does the same as before
