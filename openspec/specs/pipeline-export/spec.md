# pipeline-export Specification

## Purpose

Defines the finished model a user gets in each format: what it holds, where it stands, how its surface is shaded, and what the user learns when something about it can go wrong.

## Requirements

### Requirement: The model holds the surface unchanged
The model SHALL have every triangle of the surface it was made from, with its corners at the same positions, its front on the same side and its place in the image. Positions SHALL be exact in single precision.

#### Scenario: Every triangle
- **WHEN** a surface has two triangles over the same three corners, back to back
- **THEN** the model has both, in every format

#### Scenario: Read with another program
- **WHEN** a model is read by a program that did not write it
- **THEN** its positions, moved back to the scan's axes, are those of the surface, and every corner has the same place in the image

#### Scenario: Front and back
- **WHEN** the surface faces -Y in the scan
- **THEN** the model's triangles face the same side of the object, not the opposite one

### Requirement: The model has Y up
Every model SHALL have Y up, metres as its unit, and the scan's X as its X. A scan position (x, y, z) without the shift SHALL be (x, z, -y) in the model.

#### Scenario: A tower
- **WHEN** a scan of a tower with Z up becomes a GLB, FBX or OBJ
- **THEN** the tower stands upright in a program that expects Y up

### Requirement: The colours are one JPEG
A model with colours SHALL hold the colour image as a JPEG of quality 90 with the size of the original. It SHALL be compressed once. GLB and FBX SHALL hold it inside, and an OBJ SHALL have it as a file next to it.

#### Scenario: Compressed once
- **WHEN** the same surface is written as GLB, FBX and OBJ
- **THEN** the image has the same bytes in all three

#### Scenario: The right way up
- **WHEN** each corner of a rectangle has its own colour
- **THEN** each corner has that colour in the model as well

### Requirement: The viewer lights the model as it does by default
No file of a model SHALL hold a lamp or ask for anything about light. A model with colours SHALL have the image as the plain colour of its surface, not metallic and without gloss of its own. FBX and OBJ SHALL have white under the image.

#### Scenario: A viewer with lights
- **WHEN** a GLB with colours is opened in a viewer that lights models
- **THEN** the viewer lights it like any other model, and the GLB uses no extension

#### Scenario: A program that shows gloss
- **WHEN** an FBX with colours is opened in a program that uses the material's gloss
- **THEN** no part of the surface shines or gets paler because of the material

### Requirement: Both sides are visible where the format can say so
Every GLB SHALL ask for both sides of its surface to be visible.

#### Scenario: Seen from behind
- **WHEN** a wall that was scanned from one side is looked at from the other in a viewer that follows the request
- **THEN** the wall is visible

### Requirement: The surface looks smooth
Every model SHALL carry one normal for each vertex of the surface, with length 1, made from all the triangles around the vertex, larger ones counting more. It SHALL be the same in every triangle at that vertex, also on both sides of an edge between two patches of the image, and the same in every format. It SHALL point to the side where the triangles around the vertex have their front.

#### Scenario: A round object
- **WHEN** a figurine with colours is looked at from close by in a viewer with lights
- **THEN** no single triangles and no lines between patches show in its shading

#### Scenario: A sphere
- **WHEN** a sphere with its front outside becomes a model
- **THEN** every normal points outward

#### Scenario: Triangles that cancel each other
- **WHEN** all triangles at a vertex lie back to back, or have no area
- **THEN** its normal still has length 1

#### Scenario: Three formats
- **WHEN** the same surface is written as GLB, FBX and OBJ
- **THEN** the normals are equal, in the OBJ to four digits

### Requirement: A GLB follows the format's rules
Every GLB SHALL pass the glTF validator of the Khronos Group without an error or a warning.

#### Scenario: The official validator
- **WHEN** a GLB with colours or without, near zero or at survey coordinates, is checked with the validator
- **THEN** it reports no error and no warning

### Requirement: A scan without colours gives a grey model
A model without colours SHALL be a plain, light, neutral grey in every format, without gloss.

#### Scenario: A stone tool
- **WHEN** a scan without colours becomes a model
- **THEN** a viewer with lights shows its shape by light and shade

### Requirement: The model stands at the scan's coordinates
A GLB or FBX SHALL have vertices near zero and a transform that moves them by exactly the shift. With `--move-to-origin` it SHALL have no such transform. An OBJ SHALL stay near zero.

#### Scenario: Survey coordinates
- **WHEN** a scan with the shift 500040 4100030 812 becomes a GLB or FBX
- **THEN** the file's transform moves the model by exactly 500040, 812 and -4100030 along X, Y and Z, in double precision

#### Scenario: Coordinates with a zone number
- **WHEN** the scan lies around 32,500,041 m in X
- **THEN** a scan position worked out from the file is right to the precision of the vertices, not a metre off

#### Scenario: Left near zero
- **WHEN** the same scan becomes a GLB with `--move-to-origin`
- **THEN** the model is near zero and the offset file holds the shift

### Requirement: A scan far from zero is pointed out
When a GLB or FBX will stand so far from zero that single precision has steps wider than the detail there, the run SHALL say after ingest that some programs show such a model jagged or not at all, and SHALL name `--move-to-origin`.

#### Scenario: A survey
- **WHEN** a scan with a detail of 1.8 cm lies at 4,100,030 m, and the output is `church.glb`
- **THEN** the run says so before meshing starts, and goes on

#### Scenario: Not far
- **WHEN** the same scan lies within 100,000 m of zero
- **THEN** the run says nothing about it

#### Scenario: Near zero anyway
- **WHEN** the output is an OBJ, or the run has `--move-to-origin`
- **THEN** the run says nothing about it

### Requirement: The run says where a model near zero belongs
When a model gets an offset file, the run SHALL say that the model lies near zero and name that file.

#### Scenario: OBJ
- **WHEN** the output is `church.obj`
- **THEN** the run names `church.offset.json`

### Requirement: The model tells nothing about the computer
No file of a model SHALL contain a path of the computer it was made on. Files of one model SHALL name each other without a folder.

#### Scenario: An FBX that is passed on
- **WHEN** an FBX with colours is searched for the name of the output folder or of the user's home folder
- **THEN** neither is found

#### Scenario: A name with a space
- **WHEN** the output is `my church.obj`
- **THEN** the files name each other as `my church.mtl` and `my church.jpg`, and the OBJ opens with its colours

### Requirement: Only FBX needs Blender
Writing a GLB or OBJ SHALL work without Blender.

#### Scenario: No Blender
- **WHEN** the command runs where `blender` is not on the path, and unwrapping does not need it
- **THEN** a GLB or OBJ is written

### Requirement: An unfinished model is not handed over
When a file of the model cannot be written completely, or the textured mesh cannot be read completely, export SHALL fail with the name of the file and the reason, and leave no part of a model in the working folder. A GLB that would exceed the 4 GB its format allows SHALL be refused with a message that names `--triangles`.

#### Scenario: The disk is full
- **WHEN** the disk fills up while the image, the GLB, the OBJ or the FBX is written
- **THEN** the message names the stage and says that no space is left, without a traceback

#### Scenario: A damaged textured mesh
- **WHEN** the OBJ or the image of the textured mesh ends early
- **THEN** export fails and names the file, and no model is written

### Requirement: Export can be stopped at any moment
Ctrl-C SHALL end export within two seconds. No process SHALL remain when the command has ended, also when it was killed.

#### Scenario: Ctrl-C
- **WHEN** the user presses Ctrl-C while the image is compressed or while Blender writes the FBX
- **THEN** the command ends within two seconds and no file of the model exists

#### Scenario: The command is killed
- **WHEN** the command is killed during export
- **THEN** every process it started ends by itself

### Requirement: Export fits into the memory
On a machine with 16 threads, export of a surface of 1 million triangles with an image of 8192 px SHALL need less than 3 GB in all its processes together, in every format.

#### Scenario: The sample scan
- **WHEN** the church is exported in each format
- **THEN** all processes of export together stay below 3 GB
