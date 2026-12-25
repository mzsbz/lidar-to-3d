# rebuild-assembly Specification

## Purpose

Defines how the scripts of a building become one Blender file: from nothing, with one command, always with the same result, and with every part named and traceable to the parts list.

## Requirements

### Requirement: One command builds the church from nothing
One command SHALL build the Blender file from the scripts in git alone. It SHALL NOT read an earlier build or the blueprint. The file SHALL appear under its name only when it is complete.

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
The build SHALL be able to run twice and compare the results: the parts, their hierarchy and marks, every triangle, and the settings of the materials. A difference SHALL be an error that names the first parts that differ.

#### Scenario: Equal
- **WHEN** the church is built twice from the same scripts
- **THEN** the comparison finds no difference

#### Scenario: Noise that follows the clock
- **WHEN** a script moves the corners of one part by random amounts that differ from run to run
- **THEN** the comparison fails and names that part

### Requirement: Nothing of the scan is in the church
The church file SHALL contain no surface and no picture of the scan. The build SHALL refuse a file that contains an image or refers to another Blender file.

#### Scenario: A picture sneaks in
- **WHEN** a region loads an image
- **THEN** the build stops, and the message names the image
