# Spec Delta

## ADDED Requirements

### Requirement: Film pictures stand on a neutral floor
A building SHALL be able to record a floor for its film pictures. It SHALL begin at the lower edge of the building's ground and fade into the horizon without a line. It SHALL NOT be in the church file or in a comparison picture, and it SHALL NOT change the light on the building noticeably. Without a recorded floor the film pictures SHALL stay as they are.

#### Scenario: No line at the horizon
- **WHEN** a house on a piece of ground with such a floor is drawn from a height of 2 m in both lights
- **THEN** from one row of pixels to the next, across 40 rows above and below the horizon beside the house, the brightness changes by at most 6 of 255

#### Scenario: The light stays
- **WHEN** the church is drawn from the main camera in the afternoon with the floor
- **THEN** the front opening of the right bell chamber differs from the picture on the ground that the user approved by at most 5 of 255

#### Scenario: Only in film pictures
- **WHEN** the church is built, and a comparison picture is drawn
- **THEN** neither the church file nor the picture contains the floor
