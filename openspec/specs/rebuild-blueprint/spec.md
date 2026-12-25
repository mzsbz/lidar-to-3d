# rebuild-blueprint Specification

## Purpose

Defines the blueprint of a building that is rebuilt from its scan: one coordinate system recorded in git, and the scan's points, surface, views and sections in it, so that whoever models can measure instead of guess.

## Requirements

### Requirement: One recorded frame
A building SHALL have one frame, recorded in git: metres, Z up, the front facing -Y, the origin at the middle of the front, with height zero on the ground in front of it, at the foot of any steps. Every file, view and dimension of the rebuild SHALL use it.

#### Scenario: The origin
- **WHEN** the scan's point on the ground at the middle of the front is moved into the frame
- **THEN** it is at 0, 0, 0 within 2 cm

#### Scenario: The front
- **WHEN** a generated house whose front is turned by 44.3 degrees is measured
- **THEN** its front faces -Y in the frame within 0.05 degrees

### Requirement: The frame does not move by itself
Measuring the frame again SHALL report how far the result is from the recorded one and SHALL NOT change the record unless asked to.

#### Scenario: Measured again
- **WHEN** the frame is measured for a building that already has one
- **THEN** the difference in angle and position is printed, and the recorded frame is unchanged

### Requirement: The scan at full detail
The blueprint SHALL hold every point of the scan that has a finite position, with its colour, in the frame. Making it SHALL NOT hold the whole scan in memory.

#### Scenario: No point is lost
- **WHEN** the blueprint of a scan with 3 points without a finite position is made
- **THEN** it holds all points of the scan except those 3

#### Scenario: A box
- **WHEN** the points of a box are asked for
- **THEN** exactly the points inside it come back, also when it crosses the pieces in which they are stored

### Requirement: Straight-on views are to scale
The blueprint SHALL hold straight-on views of the front, back, left, right and top in the scan's colours, and as plain grey shapes. Every view SHALL record which place each pixel shows.

#### Scenario: A known corner
- **WHEN** a corner of a generated house is looked up in a view
- **THEN** its pixel is where the corner is drawn, within 2 pixels

### Requirement: Sections are to scale
The blueprint SHALL hold level and upright sections through the scan's surface, with a grid in metres and the scan's own points near the cut.

#### Scenario: A level section
- **WHEN** a generated house 6 m wide and 8 m deep is cut at half the height of its walls
- **THEN** the outline measures 6 by 8 m within 1 cm

### Requirement: Any place can be drawn
A command SHALL draw a view or a section of any box at a chosen scale, of the scan, of the rebuild or, for a section, of both together.

#### Scenario: Scan and rebuild in one section
- **WHEN** a section of both is drawn where the rebuild's wall is 5 cm behind the scan's
- **THEN** the two lines are 5 cm apart in the drawing

### Requirement: A blueprint belongs to its frame and scan
The blueprint SHALL be made again by one command and SHALL record the frame, scan and model that it was made from. A command that reads a blueprint made from another frame SHALL refuse and say how to make it again.

#### Scenario: The frame changed
- **WHEN** the recorded frame is changed after the blueprint was made and a check is started
- **THEN** the check refuses, and the message names the command that makes the blueprint

#### Scenario: Another scan
- **WHEN** a blueprint is made from a scan whose number of points differs from the one the frame was measured on
- **THEN** the command refuses before it writes anything

### Requirement: No GPU is needed
Every command of the rebuild SHALL work without a GPU. One MAY be used when it is there.

#### Scenario: A machine without a GPU
- **WHEN** a view is drawn in Blender where no GPU is found
- **THEN** it is computed on the processor, and the picture is not blank
