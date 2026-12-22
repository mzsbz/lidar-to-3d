# pipeline-stage-files Specification

## Purpose

Defines the files the stages hand to each other in the working folder and what makes each one valid, so that a stage can be built, tested and inspected without the others.

## Requirements

### Requirement: Stages hand over files at fixed names
Each stage SHALL take its input from, and leave its result in, the working folder, under a fixed name per kind of file. A stage SHALL need nothing from an earlier stage except those files.

#### Scenario: A stage runs alone
- **WHEN** the files a stage reads are put in an empty folder by hand
- **THEN** the stage can run on them without any other stage having run

#### Scenario: The folder is moved
- **WHEN** a kept working folder is moved elsewhere
- **THEN** its files are still valid, because none of them contains an absolute path

### Requirement: Positions share one frame
All positions SHALL be in metres with Z up, in the scan's own axes. Both clouds SHALL record the same shift, three numbers in double precision, such that a stored position plus the shift is the position in the scan. The mesh and the textured mesh SHALL use the same shifted positions as the clouds.

#### Scenario: Small coordinates
- **WHEN** a scan's coordinates need no shift
- **THEN** both clouds record a shift of 0 0 0

#### Scenario: Large coordinates
- **WHEN** a cloud is written with the shift 500000.25 4100000.5 0
- **THEN** reading it gives the stored positions unchanged and exactly that shift

### Requirement: Working cloud
The working cloud SHALL be a binary PLY file with at least one point, each with a single-precision x, y and z, and the shift. It SHALL have no colours.

#### Scenario: Ordinary viewer
- **WHEN** a working cloud is opened in a program that reads PLY
- **THEN** its points are shown, because the shift is in a comment such programs ignore

### Requirement: Colour cloud
The colour cloud SHALL be a binary PLY file with at least one point, each with a single-precision x, y and z and an 8-bit red, green and blue, and the shift.

#### Scenario: Colours survive
- **WHEN** a colour cloud is written and read again
- **THEN** every point has the same position and the same 8-bit colour

### Requirement: Mesh
The mesh SHALL be a binary PLY file with at least one triangle, single-precision vertices, and only triangles. It SHALL have no colours and no UVs.

#### Scenario: Blender reads it
- **WHEN** Blender imports a mesh file
- **THEN** it has the same triangles, at the same positions and with Z up

### Requirement: Textured mesh
The textured mesh SHALL be an OBJ file with Z up, a UV for every corner of every triangle and one material, together with its MTL file and one PNG colour image. The files SHALL refer to each other by relative path.

#### Scenario: Blender reads it
- **WHEN** Blender imports a textured mesh with Z up
- **THEN** its positions are unchanged, every corner has its UV, and the image loads

#### Scenario: The image is missing
- **WHEN** a stage leaves a textured mesh without its image
- **THEN** the run fails and names the missing file

### Requirement: Model
The model SHALL be one GLB file, or an OBJ file with an MTL file and a PNG image that have the same name before the extension.

#### Scenario: OBJ
- **WHEN** the output is `church.obj`
- **THEN** the model is `church.obj`, `church.mtl` and `church.png`

#### Scenario: A file is missing or empty
- **WHEN** export leaves a model with a file missing or empty
- **THEN** the run fails, names the file, and puts nothing at the output path

### Requirement: Invalid content is not handed over
Writing a cloud or a mesh SHALL fail when it would be empty or its arrays do not fit together. Reading a cloud SHALL fail when any of its points cannot be read. An empty result SHALL never be passed on as if it were valid.

#### Scenario: Empty cloud
- **WHEN** a stage tries to write a cloud without points
- **THEN** it fails and no file is written

#### Scenario: Damaged cloud
- **WHEN** a stage reads a cloud file that is not a valid PLY
- **THEN** it fails and names the file, instead of continuing with zero points

#### Scenario: Cloud cut short
- **WHEN** a stage reads a cloud file that ends before its last point
- **THEN** it fails and names the file, instead of continuing with arbitrary values in place of the missing points
