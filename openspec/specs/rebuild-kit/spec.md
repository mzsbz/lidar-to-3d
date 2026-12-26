# rebuild-kit Specification

## Purpose

Defines the kit of a rebuild: the materials and the builders of repeated parts that its regions share, and the samples on which they are judged before any region uses them.

## Requirements

### Requirement: Shared materials and builders have one home
A material or a repeated part that more than one region needs SHALL be made in the kit. The kit SHALL NOT read a region.

#### Scenario: Two regions use one material
- **WHEN** two regions ask the kit for the red plaster
- **THEN** the church file holds one such material, and both use it

#### Scenario: The kit reads a region
- **WHEN** a file of the kit imports the script of a region
- **THEN** the project's tests fail and name both

### Requirement: Builders work to measure
A builder SHALL take its sizes from the region that calls it and SHALL return parts of that size, within 1 cm, whose faces look outwards. A size that cannot be built SHALL be refused with a message that names it.

#### Scenario: A window
- **WHEN** a window 1.21 m wide, 0.35 m deep and 2.21 m high is asked for
- **THEN** its parts together measure that, within 1 cm

#### Scenario: A moulding around a corner
- **WHEN** a moulding runs around a corner of 90 degrees
- **THEN** both runs meet in one mitre, without a gap and without overlapping

#### Scenario: An impossible size
- **WHEN** a window is asked for that is narrower than its own frame
- **THEN** the build stops, and the message names the width

### Requirement: The caller says how worn a part is
A builder SHALL make its parts whole and clean unless the region that calls it chooses a worn material. What the scan shows at one place SHALL come from the outlines of that place, and no other part of the same kind SHALL get it.

#### Scenario: One door with peeled paint
- **WHEN** two doors are built and the outline of a peeled place is put on the left leaf of the first one
- **THEN** that leaf shows it there, and neither its right leaf nor the other door shows a mark

#### Scenario: A rusty railing
- **WHEN** a balcony is asked for with the rusty metal for its railing, and another one without it
- **THEN** the first railing is rusty, and the second one has the usual white paint

### Requirement: Everything in the kit has a sample
Each material and each builder of the kit SHALL be shown by at least one sample.

#### Scenario: A forgotten material
- **WHEN** the kit gets a material that no sample shows
- **THEN** the project's tests fail and name it

### Requirement: Samples are drawn without a region
One command SHALL build the samples and draw each in the late afternoon and in the overcast light. It SHALL work while every region is empty and SHALL NOT change the church file.

#### Scenario: All regions are empty
- **WHEN** the samples are drawn and no region is built
- **THEN** each sample has a picture in both lights, and an existing church file is unchanged

#### Scenario: One sample alone
- **WHEN** one sample is asked for by name
- **THEN** only its pictures are drawn again

### Requirement: One sheet shows them all
The command SHALL put all samples on one picture that can be read on a phone: 1080 pixels wide, at most two pictures side by side, each sample named in letters at least 40 pixels high.

#### Scenario: On a phone
- **WHEN** the sheet is shown 390 pixels wide
- **THEN** the names are at least 14 pixels high, and both lights of a sample are side by side

### Requirement: A copied place is shown beside the scan
A sample that copies a place of the building SHALL be shown next to the scan, from the same side, of the same box and at the same scale.

#### Scenario: The red wall
- **WHEN** the sample of the red wall is drawn
- **THEN** the scan and the new wall show the same box of the right nave wall at the same scale

#### Scenario: No blueprint
- **WHEN** such a sample is drawn where no blueprint exists
- **THEN** the command refuses, and the message says how to make one

### Requirement: Samples obey the rules of the church
Samples SHALL contain no picture and no reference to another Blender file, and SHALL come out the same when they are built twice.

#### Scenario: An image in a material
- **WHEN** a material of the kit loads an image
- **THEN** the command stops, and the message names the image

#### Scenario: Built twice
- **WHEN** the samples are built twice from the same scripts
- **THEN** the comparison finds no difference in shapes, in what is stored on them, or in materials
