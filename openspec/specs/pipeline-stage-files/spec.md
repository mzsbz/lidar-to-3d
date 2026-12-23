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
In the files that one stage hands to the next, all positions SHALL be in metres with Z up, in the scan's own axes. Both clouds SHALL record the same shift, three numbers in double precision, such that a stored position plus the shift is the position in the scan. The mesh and the textured mesh SHALL use the same shifted positions as the clouds. Export SHALL be given the shift together with them.

#### Scenario: Small coordinates
- **WHEN** a scan that lies near zero is ingested
- **THEN** its clouds are shifted by whole metres in the same way as those of a scan with large coordinates, and record the shift

#### Scenario: Large coordinates
- **WHEN** a cloud is written with the shift 500000.25 4100000.5 0
- **THEN** reading it gives the stored positions unchanged and exactly that shift

### Requirement: Working cloud
The working cloud SHALL be a binary PLY file with at least one point, each with a single-precision x, y and z, the shift, and the detail: the width in metres of the cubes it was thinned to, in double precision. It SHALL have no colours.

#### Scenario: Ordinary viewer
- **WHEN** a working cloud is opened in a program that reads PLY
- **THEN** its points are shown, because the shift and the detail are in comments such programs ignore

#### Scenario: The detail survives
- **WHEN** a working cloud is written with the detail 0.018232475
- **THEN** reading it gives exactly that number

#### Scenario: No usable detail
- **WHEN** a stage reads the detail of a working cloud that has none, or one that is not a finite number above zero
- **THEN** it fails and names the file

### Requirement: Colour cloud
The colour cloud SHALL exist only when the scan has colours. It SHALL be a binary PLY file with at least one point, each with a single-precision x, y and z and an 8-bit red, green and blue, and the shift.

#### Scenario: Colours survive
- **WHEN** a colour cloud is written and read again
- **THEN** every point has the same position and the same 8-bit colour

#### Scenario: No colours
- **WHEN** the scan has no colours
- **THEN** the working folder has no colour cloud

### Requirement: Mesh
The mesh SHALL be a binary PLY file with at least one triangle, single-precision vertices, and only triangles. It SHALL have no colours and no UVs.

#### Scenario: Blender reads it
- **WHEN** Blender imports a mesh file
- **THEN** it has the same triangles, at the same positions and with Z up

### Requirement: Textured mesh
The textured mesh SHALL be an OBJ file with Z up, the triangles of the mesh in the same order, a UV from 0 to 1 for every corner of every triangle and one material, together with its MTL file and one PNG colour image. The image SHALL be square and have 8-bit red, green and blue without transparency. The files SHALL refer to each other by relative path.

#### Scenario: Blender reads it
- **WHEN** Blender imports a textured mesh with Z up
- **THEN** its positions are unchanged, every corner has its UV, and the image loads

#### Scenario: The image is missing
- **WHEN** a stage leaves a textured mesh without its image
- **THEN** the run fails and names the missing file

### Requirement: Model
The model SHALL be one GLB file, one FBX file, or an OBJ file with an MTL file and a JPEG image that have the same name before the extension. A model without a texture SHALL have no image. The offset file, where the model has one, SHALL count as a file of the model.

#### Scenario: OBJ
- **WHEN** the output is `church.obj` and the scan has colours
- **THEN** the model is `church.obj`, `church.mtl`, `church.jpg` and `church.offset.json`

#### Scenario: Grey OBJ
- **WHEN** the output is `church.obj` and the scan has no colours
- **THEN** the model is `church.obj`, `church.mtl` and `church.offset.json`

#### Scenario: GLB and FBX
- **WHEN** the output is `church.glb` or `church.fbx`
- **THEN** the model is that one file, and with `--move-to-origin` also `church.offset.json`

#### Scenario: A file is missing or empty
- **WHEN** export leaves a model with a file missing or empty
- **THEN** the run fails, names the file, and puts nothing at the output path

### Requirement: Offset file
The offset file SHALL belong to a model whose main file cannot say where it stands: every OBJ, and a GLB or FBX made with `--move-to-origin`. It SHALL have the model's name with the extension `.offset.json` and hold the shift as three numbers in metres, in the scan's axes with Z up, and a sentence that says how to get from a position in the model, which has Y up, to the position in the scan.

#### Scenario: Content
- **WHEN** an offset file is written for the shift 500040 4100030 812
- **THEN** it is JSON whose `offset` is `[500040.0, 4100030.0, 812.0]`
- **AND** its `note` says that scan x = model x + 500040, scan y = 4100030 - model z, and scan z = model y + 812
- **AND** it says that in a program that turns the model so that Z is up, the scan position is the shown position plus the offset

#### Scenario: Following the sentence
- **WHEN** the sums of the `note` are done with a vertex of the OBJ, or of a GLB or FBX made with `--move-to-origin`
- **THEN** the result is the position in the scan

#### Scenario: Which models have one
- **WHEN** the models `church.glb`, `church.fbx` and `church.obj` are made without `--move-to-origin`
- **THEN** only `church.obj` has an offset file, and with the option all three have

### Requirement: Invalid content is not handed over
Writing a cloud or a mesh SHALL fail when it would be empty or its arrays do not fit together. Writing a cloud SHALL also fail when a stored position would not be a finite number. Reading a cloud SHALL fail when any of its points cannot be read, and reading a mesh when any of its vertices or triangles cannot be read. An empty result SHALL never be passed on as if it were valid.

#### Scenario: Empty cloud
- **WHEN** a stage tries to write a cloud without points
- **THEN** it fails and no file is written

#### Scenario: A position too large to store
- **WHEN** a stage tries to write a cloud with a position beyond single precision, such as 1e300
- **THEN** it fails and no file is written

#### Scenario: Damaged cloud
- **WHEN** a stage reads a cloud file that is not a valid PLY
- **THEN** it fails and names the file, instead of continuing with zero points

#### Scenario: Cloud cut short
- **WHEN** a stage reads a cloud file that ends before its last point
- **THEN** it fails and names the file, instead of continuing with arbitrary values in place of the missing points

#### Scenario: Damaged mesh
- **WHEN** a stage reads a mesh file that is not a valid PLY, ends before its last triangle, or has a triangle that names a vertex that does not exist
- **THEN** it fails and names the file
