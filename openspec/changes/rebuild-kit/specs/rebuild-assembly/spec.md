# Spec Delta

## ADDED Requirements

### Requirement: The build hands outlines to regions
The build SHALL read and check the outlines of all walls before any region is built, and SHALL hand a region those that it asks for by name. A region SHALL NOT open a file itself.

#### Scenario: A damaged file
- **WHEN** a file of outlines is not valid
- **THEN** the build stops before the first region, and an earlier church file is unchanged

#### Scenario: An unknown wall
- **WHEN** a region asks for the outlines of a wall that has none
- **THEN** the build stops, and the message names the region and the walls that have outlines

## MODIFIED Requirements

### Requirement: One command builds the church from nothing
One command SHALL build the Blender file from the scripts and the lists in git alone, outlines included. It SHALL NOT read an earlier build or the blueprint. The file SHALL appear under its name only when it is complete.

#### Scenario: Without a blueprint
- **WHEN** the church is built where neither a blueprint nor an earlier build exists
- **THEN** the complete church file is written

#### Scenario: A region fails
- **WHEN** the script of a region raises an error
- **THEN** the message names the region, and an earlier church file is unchanged

### Requirement: A second build is equal
The build SHALL be able to run twice and compare the results: the parts, their hierarchy and marks, every triangle, the values stored on the meshes, and the settings of the materials. A difference SHALL be an error that names the first parts that differ.

#### Scenario: Equal
- **WHEN** the church is built twice from the same scripts
- **THEN** the comparison finds no difference

#### Scenario: Noise that follows the clock
- **WHEN** a script moves the corners of one part by random amounts that differ from run to run
- **THEN** the comparison fails and names that part

#### Scenario: A stored value that follows the clock
- **WHEN** a script stores random values on the mesh of one part, which materials read, and they differ from run to run
- **THEN** the comparison fails and names that part and the value

### Requirement: Nothing of the scan is in the church
The church file SHALL contain no surface and no picture of the scan. Sizes and outlines that were measured in it are numbers and no picture. The build SHALL refuse a file that contains an image or refers to another Blender file, also when a script made the image itself.

#### Scenario: A picture sneaks in
- **WHEN** a region loads an image
- **THEN** the build stops, and the message names the image

#### Scenario: A drawn image
- **WHEN** a region draws an image from outlines instead of using them on the wall
- **THEN** the build stops, and the message names the image
