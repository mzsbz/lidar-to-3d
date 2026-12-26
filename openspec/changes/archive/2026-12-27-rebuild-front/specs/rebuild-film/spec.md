# Spec Delta

## ADDED Requirements

### Requirement: The warmth of the afternoon can be tried
The warmth of the afternoon sun SHALL be one recorded number, a colour temperature. The command SHALL be able to draw the late afternoon with other temperatures without changing the recorded one. Each such picture SHALL carry its temperature in its name. The direction and the height of the sun SHALL NOT change with it.

#### Scenario: Two candidates
- **WHEN** the main camera is asked for with 4300 and 5000 kelvin
- **THEN** two pictures are drawn whose names say 4300 and 5000, and the usual picture of the late afternoon is unchanged

#### Scenario: Cooler
- **WHEN** a white house is drawn with 3700 and with 5000 kelvin
- **THEN** its lit side is less red in the second picture, and its shadows lie in the same place

#### Scenario: Not in the overcast light
- **WHEN** a temperature is asked for together with the overcast light
- **THEN** the command refuses, and the message says that only the late afternoon has one

### Requirement: The scan from the film cameras
The command SHALL be able to draw the scan from the film cameras, in its own colours, so that a film picture can be laid beside it. It SHALL need no built church for that.

#### Scenario: Side by side
- **WHEN** the scan is drawn from the camera of the door
- **THEN** the picture has the size of the film picture, and a corner that both have is in the same place, within 5 pixels

#### Scenario: No blueprint
- **WHEN** the scan is asked for where no blueprint exists
- **THEN** the command refuses, and the message says how to make one

### Requirement: The framing shows the whole front
The main picture and the straight-on one SHALL show the church's front from the lowest step to the tips of both towers, and the picture of the door SHALL show it from the lowest step to the tops of the front windows.

#### Scenario: Nothing is cut off
- **WHEN** the tips of the tower rods, the corners of the lowest step and the tops of the front windows are looked up in the film cameras of the church
- **THEN** each lies in the pictures that have to show it, at least 10 pixels from the edge
