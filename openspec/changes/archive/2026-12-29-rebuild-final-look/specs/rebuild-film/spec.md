# rebuild-film

## MODIFIED Requirements

### Requirement: Late afternoon light
Film pictures SHALL be drawn in the light of a late afternoon: a low, warm sun with a visible sky. The sun SHALL stand at the front right, unless the film camera records another side for it. Its height, its warmth and its strength SHALL be the same for every camera, and the sky SHALL turn with it.

#### Scenario: The lit sides
- **WHEN** a plain white house is drawn in this light
- **THEN** its right side is brighter than its left one and redder than in the overcast light

#### Scenario: A red wall and a white one
- **WHEN** a house of red plaster and a white one are drawn in this light
- **THEN** the lit red wall is deeper in colour than in the overcast light and hardly brighter, and the white wall stays light

#### Scenario: A camera with a sun of its own
- **WHEN** a symmetrical house is drawn from the front right in the usual light, and in the same run from the front left by a camera whose sun stands at the front left
- **THEN** the second picture is the mirror image of the first one, within 3 of 255 in the mean of each square of 10 pixels

#### Scenario: A sun without a side
- **WHEN** a film camera records its sun as 0, 0
- **THEN** the building is refused, and the message names the camera's entry and `sun`

### Requirement: Film pictures stand on a neutral floor
A building SHALL be able to record a floor for its film pictures. It SHALL fade into the horizon without a line. Neither the floor nor what is added to the side of the ground SHALL be in the church file or in a comparison picture, and they SHALL NOT change the light on the building noticeably. Without a recorded floor the film pictures SHALL stay as they are.

#### Scenario: No line at the horizon
- **WHEN** a house on a piece of ground with such a floor is drawn from a height of 2 m in both lights
- **THEN** from one row of pixels to the next, across 40 rows above and below the horizon beside the house, the brightness changes by at most 6 of 255

#### Scenario: The light stays
- **WHEN** the church is drawn from the main camera in the afternoon with the floor
- **THEN** the mean of each square of 10 pixels on the church differs from the picture that was drawn before the floor became a plane by at most 3 of 255

#### Scenario: Only in film pictures
- **WHEN** the church is built, and a comparison picture is drawn
- **THEN** neither the church file nor the picture contains the floor

## ADDED Requirements

### Requirement: Large film pictures
The command SHALL be able to draw film pictures twice as wide and twice as high as recorded, with the same framing. Their names SHALL say so, and the usual pictures SHALL stay as they are. No GPU SHALL be needed for it.

#### Scenario: One large picture
- **WHEN** the main camera of the church is asked for in the afternoon and large
- **THEN** exactly one picture is drawn, 3840 by 2160 pixels, its name says that it is large, and the usual picture of that camera is unchanged

### Requirement: The floor is one plane below the ground
The floor of the film pictures SHALL be one plane: of all planes that are nowhere above the lower edge of the building's ground, the one that is highest in the mean along that edge. The side of the ground SHALL reach down to it all around, so that no gap is left. The floor SHALL be lit as if it were level.

#### Scenario: Ground that rises unevenly
- **WHEN** the floor is made for ground that rises by 2 m to the back and has a mound at its right edge
- **THEN** all of the floor lies in one plane, the plane touches the lower edge and is nowhere above it, and the added side closes the gap between them all around
