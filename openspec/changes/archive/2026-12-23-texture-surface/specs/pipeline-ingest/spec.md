# Spec Delta

## ADDED Requirements

### Requirement: A point that is exactly black has no colour
Ingest SHALL treat a point whose red, green and blue are all exactly 0 in the scan as a point without a colour. Such a point SHALL count for the working cloud like any other, and SHALL NOT count for the colour cloud. When at least one in a thousand of the used points is like that, ingest SHALL say how many there are and that their places take the colour of the nearest point that has one.

#### Scenario: Black and coloured points in one cube
- **WHEN** a cube of the colour cloud holds a black point at 1.000 and one at 1.002 with the colour 200 100 50
- **THEN** its point is at 1.002 with the colour 200 100 50
- **AND** the point of the working cloud is at 1.001

#### Scenario: Only black points in a cube
- **WHEN** all points in a cube of the colour cloud are black
- **THEN** the colour cloud has no point there, and the working cloud has one

#### Scenario: Almost black
- **WHEN** a point has the 16-bit colour 1 0 0, or the 8-bit colour 0 0 1
- **THEN** it has a colour, also when that is 0 0 0 in 8 bits

#### Scenario: A share that is worth a remark
- **WHEN** 47 of 1000 points are black
- **THEN** the run says that 47 points have no colour, and what happens to their places

#### Scenario: A few black points
- **WHEN** 1 of 2000 points is black
- **THEN** the run says nothing about it

## MODIFIED Requirements

### Requirement: Points in a cube become their average
Each point of the working cloud SHALL be the average position of all used points in its cube. Each point of the colour cloud SHALL be the average position and the average colour, rounded to whole numbers, of the used points in its cube that have a colour. The result SHALL NOT depend on the order of the points beyond rounding, nor on how the file was divided for reading.

#### Scenario: Two points in one cube
- **WHEN** a cube holds a point at 1.000 with red 10 and one at 1.002 with red 20
- **THEN** its point is at 1.001 with red 15

#### Scenario: A cube whose points are far apart in the file
- **WHEN** the first and the last point of a large file share a cube
- **THEN** the cloud has one point for that cube, the average of all its points

### Requirement: Detail follows the size of the used part
The working cloud SHALL have at most one point per cube with an edge of 1/4000 of the longest side of the used points, or of the length given with `--detail`. The colour cloud's cubes SHALL be half as wide. The used points are the valid ones inside the crop box, or all valid ones without a box, whether they have a colour or not.

#### Scenario: Default detail
- **WHEN** the used points span 73 m on their longest side
- **THEN** the cubes are 18.25 mm wide in the working cloud and 9.125 mm in the colour cloud

#### Scenario: Detail given
- **WHEN** the user passes `--detail 0.05`
- **THEN** the cubes are 5 cm wide in the working cloud and 2.5 cm in the colour cloud

#### Scenario: A coarse scan
- **WHEN** no two points share a cube
- **THEN** the working cloud has every used point and the colour cloud every used point with a colour, at its own position

#### Scenario: Cropped
- **WHEN** a box limits a scan of 73 m to a tower of 8 m
- **THEN** the detail follows the 8 m

### Requirement: A scan without colours
Ingest SHALL say that a scan has no colours and SHALL write only the working cloud. A scan of which every used point is exactly black SHALL count as one without colours, and ingest SHALL give that reason.

#### Scenario: Intensity only
- **WHEN** the points have an intensity and no colour
- **THEN** ingest writes the working cloud, writes no colour cloud, and says that the scan has no colours

#### Scenario: Every point is black
- **WHEN** a scan has red, green and blue, and all of them are 0
- **THEN** ingest writes the working cloud, writes no colour cloud, and says that every point is black, so that the scan counts as one without colours

#### Scenario: The cropped part is black
- **WHEN** only points outside the crop box have a colour
- **THEN** the scan counts as one without colours
