# pipeline-ingest Specification

## Purpose

Defines how a scan of any size becomes the working cloud and the colour cloud: which files can be used, how points are thinned, what the user learns on the way, and what stops the stage. The later stages work only from these two clouds.

## Requirements

### Requirement: Scans in every PLY encoding
Ingest SHALL read PLY files in ASCII and in both binary encodings, with the points as the first element and `x`, `y` and `z` in any number type. Positions SHALL be handled in double precision until the shift is taken off. Other properties of a point and later elements SHALL be ignored.

#### Scenario: The same points in every encoding
- **WHEN** the same points are stored as ASCII, little-endian and big-endian PLY
- **THEN** ingest writes the same clouds for all three

#### Scenario: Normals and faces
- **WHEN** a scan has normals, an intensity and a list of faces after its points
- **THEN** ingest writes the same clouds as without them

#### Scenario: Large coordinates
- **WHEN** a scan in double precision lies 500 km east and 4100 km north of zero
- **THEN** each stored position plus the shift is within 0.1 mm of the average of its points

### Requirement: Colours in 8 or 16 bits
Ingest SHALL accept `red`, `green` and `blue` as unsigned 8-bit or 16-bit whole numbers and SHALL scale the latter to 8 bits.

#### Scenario: 16-bit colours
- **WHEN** a point has the 16-bit colour 65535 32896 0
- **THEN** its colour in the colour cloud is 255 128 0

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

### Requirement: The working cloud records the detail
Ingest SHALL record in the working cloud the width of the cubes it was thinned to, exactly and not as printed. It SHALL do so also when the scan is coarser than the cubes.

#### Scenario: Default detail
- **WHEN** the longest side of the used points is 125 m
- **THEN** the working cloud records 0.03125

#### Scenario: Detail given
- **WHEN** the user passes `--detail 0.05`
- **THEN** the working cloud records 0.05

### Requirement: Points in a cube become their average
Each point of the working cloud SHALL be the average position of all used points in its cube. Each point of the colour cloud SHALL be the average position and the average colour, rounded to whole numbers, of the used points in its cube that have a colour. The result SHALL NOT depend on the order of the points beyond rounding, nor on how the file was divided for reading.

#### Scenario: Two points in one cube
- **WHEN** a cube holds a point at 1.000 with red 10 and one at 1.002 with red 20
- **THEN** its point is at 1.001 with red 15

#### Scenario: A cube whose points are far apart in the file
- **WHEN** the first and the last point of a large file share a cube
- **THEN** the cloud has one point for that cube, the average of all its points

### Requirement: Cropping
Ingest SHALL use only points inside the crop box, its faces included.

#### Scenario: A point on the border
- **WHEN** a point lies exactly on a face of the box
- **THEN** it is used

#### Scenario: A box without points
- **WHEN** no valid point lies inside the box
- **THEN** the run stops, and the message shows the smallest and largest coordinate of the scan on each axis

### Requirement: Every scan is shifted near zero
Ingest SHALL take off a shift of whole metres: the middle of the used points in X and Y, and their lowest point in Z, each rounded to the nearest whole number that single precision holds exactly. Up to 16,777,216 m that is every whole number. Both clouds SHALL record it.

#### Scenario: A scan near zero
- **WHEN** the used points run from -40.3 to 32.6 in X, -43.0 to 29.6 in Y and -54.3 to -24.7 in Z
- **THEN** the shift is -4 -7 -54

#### Scenario: A survey
- **WHEN** the used points run from 500000 to 500080 in X, 4100000 to 4100060 in Y and 812.4 to 840 in Z
- **THEN** the shift is 500040 4100030 812

#### Scenario: Coordinates with a zone number
- **WHEN** the middle of the used points in X is 32500041
- **THEN** the shift in X is 32500040, and a stored position plus the shift is still the position in the scan

#### Scenario: Beyond single precision
- **WHEN** the shift would be larger than any number single precision can hold, such as 1e300
- **THEN** the run stops and says that the scan lies too far from zero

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

### Requirement: A damaged scan stops the run
Ingest SHALL stop when the file holds fewer points than its header lists, or when a value of a point cannot be read. It SHALL NOT make a cloud from the rest.

#### Scenario: Cut off during copying
- **WHEN** a file lists 1000 points and ends after 900
- **THEN** the message says that 100 of 1,000 points are missing

#### Scenario: A line that cannot be read
- **WHEN** a line of an ASCII scan has a word, too few values or too many
- **THEN** the message names the number of the line in the file and shows the line

#### Scenario: An impossible colour
- **WHEN** a line of an ASCII scan has the 8-bit colour 300 or 12.5
- **THEN** the run stops and names that line

### Requirement: Invalid points are skipped and counted
Ingest SHALL leave out a point with a coordinate that is not a finite number and SHALL say how many there were. It SHALL stop when no valid point is left.

#### Scenario: Some invalid points
- **WHEN** 3 of 1000 points have a coordinate `nan` or `inf`
- **THEN** the clouds are made from the other 997, and the run says that 3 were skipped

#### Scenario: Only invalid points
- **WHEN** every point is invalid
- **THEN** the run stops and says so

### Requirement: A detail beyond the numbers is refused
Ingest SHALL stop when `--detail` is less than a millionth of the longest side of the used points. Below that, positions in single precision are too coarse for the cubes.

#### Scenario: Far too fine
- **WHEN** the used points span 73 m and the detail is 0.00001
- **THEN** the run stops and names the finest detail this scan allows

### Requirement: The run says what it did
Ingest SHALL print the size of the used part, the detail in metres, and the number of points in the scan, in the used part and in each cloud. While it reads the scan, it SHALL show its progress in percent.

#### Scenario: A stray point
- **WHEN** one point of a church lies 5 km away
- **THEN** the printed size is 5 km on that axis and the printed detail 1.25 m

#### Scenario: Output to a file
- **WHEN** the output of the command goes to a file instead of a terminal
- **THEN** the progress is written as separate lines, at most ten for each time the scan is read

### Requirement: Memory follows the points kept
Ingest SHALL NOT hold the whole scan in memory. On the sample scan of 177 million points, with 16 processors, all its processes together SHALL stay under 6 GB.

#### Scenario: The sample scan
- **WHEN** ingest runs on the sample scan with the default detail
- **THEN** its processes together never use 6 GB of memory

### Requirement: Nothing keeps running
When ingest ends, for whatever reason, none of its processes SHALL keep running. A process that ends unexpectedly SHALL stop the run with a message.

#### Scenario: Ctrl-C
- **WHEN** the user presses Ctrl-C while ingest runs, once or several times
- **THEN** the command ends as for any Ctrl-C, without a traceback from any process, and no process is left

#### Scenario: The command is killed
- **WHEN** the command itself is killed during ingest
- **THEN** the processes it started end by themselves

#### Scenario: A process is killed
- **WHEN** the system ends one of the processes, for example because memory ran out
- **THEN** the run stops with a message that says so, and does not wait forever
