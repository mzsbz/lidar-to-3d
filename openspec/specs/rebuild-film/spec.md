# rebuild-film Specification

## Purpose

Defines the pictures on which the look of a rebuild is judged: two fixed lights, of which the late afternoon can be tried in other warmths, and a set of film cameras, from which the scan can be drawn as well. They are apart from the pictures of the check.

## Requirements

### Requirement: Film cameras are recorded
A building SHALL be able to record film cameras in git, each with its place, what it looks at, its lens and the size of its picture. The church SHALL have nine, 16 to 9.

#### Scenario: The church
- **WHEN** the film pictures of the church are drawn
- **THEN** there is one for each of its nine film cameras, 16 to 9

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

### Requirement: The film cameras show every side
Together the film cameras of the church SHALL show both long sides, both rear corners and the roofs, so that every side can be judged in the light of the film.

#### Scenario: Behind the church
- **WHEN** the pictures of the left side and of both rear corners are drawn
- **THEN** each long side fills at least a quarter of one picture, and the rear wing at least a tenth of each picture of a rear corner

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
