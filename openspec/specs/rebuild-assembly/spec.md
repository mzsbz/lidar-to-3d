# rebuild-assembly Specification

## Purpose

Defines how the scripts of a building become one Blender file: from nothing, with one command, always with the same result, and with every part named and traceable to the parts list.

## Requirements

### Requirement: One command builds the church from nothing
One command SHALL build the Blender file from the scripts and the lists in git alone, outlines and tables of heights included. It SHALL NOT read an earlier build or the blueprint. The file SHALL appear under its name only when it is complete.

#### Scenario: Without a blueprint
- **WHEN** the church is built where neither a blueprint nor an earlier build exists
- **THEN** the complete church file is written

#### Scenario: A region fails
- **WHEN** the script of a region raises an error
- **THEN** the message names the region, and an earlier church file is unchanged

### Requirement: An empty region shows its rough shapes
A region that builds no part SHALL be shown with the rough shapes from the volumes. A region that builds a part SHALL be shown without them.

#### Scenario: All regions are empty
- **WHEN** the church is built and no region builds a part
- **THEN** the file holds the rough shapes of all five regions, each a closed body marked as rough

#### Scenario: One region is built
- **WHEN** only the region *front* builds parts
- **THEN** the file holds its parts, none of its rough shapes, and the rough shapes of the other four

### Requirement: Shared dimensions have one home
The dimensions where regions meet SHALL be defined once, in the volumes. A region SHALL read the volumes and the kit, and never another region.

#### Scenario: A region reads another
- **WHEN** the script of a region imports the script of another
- **THEN** the project's tests fail and name both

### Requirement: Every part is named and marked
Every part SHALL have a readable name and a place in the hierarchy under its region, and SHALL carry or inherit the number of its entry and whether it is *seen*, *partly seen* or *invented*. The build SHALL refuse a part without them.

#### Scenario: A part without a number
- **WHEN** a region builds a part that neither has nor inherits an entry's number
- **THEN** the build stops, and the message names the part

#### Scenario: One detail is invented
- **WHEN** a part of a *seen* entry is marked *invented*
- **THEN** the file keeps *invented* on that part and *seen* on the others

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

### Requirement: The build hands outlines to regions
The build SHALL read and check the outlines of all walls before any region is built, and SHALL hand a region those that it asks for by name. A region SHALL NOT open a file itself.

#### Scenario: A damaged file
- **WHEN** a file of outlines is not valid
- **THEN** the build stops before the first region, and an earlier church file is unchanged

#### Scenario: An unknown wall
- **WHEN** a region asks for the outlines of a wall that has none
- **THEN** the build stops, and the message names the region and the walls that have outlines

### Requirement: A region may have several files
The script of a region MAY be divided into files in a folder that belongs to the region. The rules for a region's script SHALL hold for these files as well. No other region and no file of the kit SHALL read them.

#### Scenario: Another region reads one
- **WHEN** the script of the towers imports a file of the front's folder
- **THEN** the project's tests fail and name both regions

#### Scenario: One of them reads another region
- **WHEN** a file of the front's folder imports the script of the towers
- **THEN** the project's tests fail and name both regions

#### Scenario: The kit reads one
- **WHEN** a file of the kit imports a file of the front's folder
- **THEN** the project's tests fail and name the file of the kit and the region
