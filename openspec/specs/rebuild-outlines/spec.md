# rebuild-outlines Specification

## Purpose

Defines how the marks on a building's walls and on the ground around it, such as repairs, stains, cracks and writing, are recorded as measured outlines, looked at beside the scan and put on the rebuilt surfaces, so that the condition of the building is copied without any picture of the scan.

## Requirements

### Requirement: Marks are measured outlines in git
The marks of a wall or of the ground SHALL be recorded in a text file in git, as points in metres in the building's frame. Each outline SHALL have a number, a kind (*repair*, *faded*, *stain*, *writing* or *crack*), the number of its entry on the parts list, and whether it is *seen*, *partly seen* or *invented*. A crack SHALL be a line with a width.

#### Scenario: A repair with a hole
- **WHEN** a repair is recorded with an outline and a second outline inside it as a hole
- **THEN** a place in the hole does not belong to the repair

#### Scenario: A mistake in the file
- **WHEN** an outline has an unknown kind, fewer than three points, or an entry that is not on the list or is left out
- **THEN** the file is refused, and the message names the file, the outline and what to fix

### Requirement: An outline is no picture
An outline SHALL hold no colour of the scan. It MAY have one tone and one softness of its edge, each a single number for the whole outline, and a stain MAY have one direction in which it runs, *down* or *across*. One smaller than 3 cm along its longer side SHALL be refused, because such grain is invented by the material.

#### Scenario: Grain
- **WHEN** a stain of 2 by 1 cm is recorded
- **THEN** the file is refused, and the message says that marks of this size belong to the material

#### Scenario: A smear that runs sideways
- **WHEN** two equal stains are put on a white wall, one that runs down and one that runs across
- **THEN** the streaks of the first are upright, and those of the second are level

#### Scenario: A direction that makes no sense
- **WHEN** a crack has a direction, or a stain has one that is neither *down* nor *across*
- **THEN** the file is refused, and the message names the outline and what to fix

### Requirement: A command proposes outlines
A command SHALL propose outlines for a box of a wall from the colours of the scan and write them where git does not track them. It SHALL NOT change a recorded file.

#### Scenario: A grey repair on a red wall
- **WHEN** a generated red wall whose tone changes slowly has a grey band across it
- **THEN** the band is proposed, and its outline is within 1 cm of the band's edge

#### Scenario: A plain shadow
- **WHEN** a part of the same wall is only darker, in the same hue
- **THEN** nothing is proposed there

#### Scenario: Outlines exist already
- **WHEN** outlines are proposed for a wall whose outlines are recorded
- **THEN** the recorded file is unchanged

### Requirement: Outlines are looked at beside the scan
A command SHALL draw recorded or proposed outlines with their numbers over the scan, next to the same view without them.

#### Scenario: A known outline
- **WHEN** an outline with a corner at a known place is drawn
- **THEN** the corner is on the pixel that the view gives for that place, within 2 pixels

### Requirement: Outlines lie on the wall where they were measured
Put on a wall, the edge of an outline SHALL be within 1 cm of its recorded line, on flat and on uneven walls. The shape of the wall SHALL stay the same. Only faces that look towards the side from which the outline was recorded SHALL get it. How the wall was divided into faces before SHALL make little difference to the number of its triangles afterwards.

#### Scenario: On an uneven wall
- **WHEN** a repair is put on a wall that leans and is uneven by 3 cm
- **THEN** seen straight on, its edge is within 1 cm of the recorded outline, and no point of the wall has moved

#### Scenario: A wall of long, narrow faces
- **WHEN** the same outline is put on a closed slab of squares of 10 cm, and on one of strips as long as the wall and 10 cm wide
- **THEN** the second one has less than one and a half times as many triangles as the first, and both stay closed

#### Scenario: Across a ledge
- **WHEN** one outline runs over a wall and over the band at its foot, which are two parts
- **THEN** each part shows its piece, and the pieces meet at the border

#### Scenario: A wall without outlines
- **WHEN** a material that can show repairs is put on a wall without any
- **THEN** no repair is seen on it

### Requirement: A mark is a part with its own number
A mark on a wall SHALL become its own part with the entry and the *seen*, *partly seen* or *invented* of its outline. Outlines that belong to the same place of an entry SHALL become one part. The border between a mark's part and the wall SHALL NOT be visible as a seam.

#### Scenario: An invented repair on a seen wall
- **WHEN** a repair recorded as *invented* is put on a wall that is *seen*
- **THEN** the church file marks the repair *invented* and the rest of the wall *seen*

#### Scenario: Two pieces of one place
- **WHEN** two outlines name the same place of the same entry
- **THEN** the check of the parts list counts them as one thing

### Requirement: A mark without an entry belongs to its wall
A mark that the parts list does not name SHALL be recorded with the entry of the wall that it lies on. Handed over below that wall, it SHALL keep its own *seen*, *partly seen* or *invented*, and the check SHALL NOT count it as a second thing.

#### Scenario: A smear on the front wall
- **WHEN** a smear with the number of the front wall and the mark *partly seen* is handed over below that wall, which is *seen*
- **THEN** the church file marks the smear *partly seen*, and the check finds one thing for the entry of the wall
