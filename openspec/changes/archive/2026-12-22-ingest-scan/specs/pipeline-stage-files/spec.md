# Spec Delta

## ADDED Requirements

### Requirement: Offset file
The offset file SHALL belong to a model whose main file cannot say where it stands: every OBJ, and a GLB or FBX made with `--move-to-origin`. It SHALL have the model's name with the extension `.offset.json` and hold the shift as three numbers in metres, in the scan's axes with Z up, and a sentence that says how to use them.

#### Scenario: Content
- **WHEN** an offset file is written for the shift 500040 4100030 812
- **THEN** it is JSON whose `offset` is `[500040.0, 4100030.0, 812.0]`
- **AND** its `note` says that a scan position is the model position, read with Z up, plus the offset

#### Scenario: Which models have one
- **WHEN** the models `church.glb`, `church.fbx` and `church.obj` are made without `--move-to-origin`
- **THEN** only `church.obj` has an offset file, and with the option all three have

## MODIFIED Requirements

### Requirement: Positions share one frame
All positions SHALL be in metres with Z up, in the scan's own axes. Both clouds SHALL record the same shift, three numbers in double precision, such that a stored position plus the shift is the position in the scan. The mesh and the textured mesh SHALL use the same shifted positions as the clouds. Export SHALL be given the shift together with them.

#### Scenario: Small coordinates
- **WHEN** a scan that lies near zero is ingested
- **THEN** its clouds are shifted by whole metres in the same way as those of a scan with large coordinates, and record the shift

#### Scenario: Large coordinates
- **WHEN** a cloud is written with the shift 500000.25 4100000.5 0
- **THEN** reading it gives the stored positions unchanged and exactly that shift

### Requirement: Colour cloud
The colour cloud SHALL exist only when the scan has colours. It SHALL be a binary PLY file with at least one point, each with a single-precision x, y and z and an 8-bit red, green and blue, and the shift.

#### Scenario: Colours survive
- **WHEN** a colour cloud is written and read again
- **THEN** every point has the same position and the same 8-bit colour

#### Scenario: No colours
- **WHEN** the scan has no colours
- **THEN** the working folder has no colour cloud

### Requirement: Model
The model SHALL be one GLB file, one FBX file, or an OBJ file with an MTL file and a PNG image that have the same name before the extension. A model without a texture SHALL have no PNG image. The offset file, where the model has one, SHALL count as a file of the model.

#### Scenario: OBJ
- **WHEN** the output is `church.obj` and the scan has colours
- **THEN** the model is `church.obj`, `church.mtl`, `church.png` and `church.offset.json`

#### Scenario: Grey OBJ
- **WHEN** the output is `church.obj` and the scan has no colours
- **THEN** the model is `church.obj`, `church.mtl` and `church.offset.json`

#### Scenario: GLB and FBX
- **WHEN** the output is `church.glb` or `church.fbx`
- **THEN** the model is that one file, and with `--move-to-origin` also `church.offset.json`

#### Scenario: A file is missing or empty
- **WHEN** export leaves a model with a file missing or empty
- **THEN** the run fails, names the file, and puts nothing at the output path

### Requirement: Invalid content is not handed over
Writing a cloud or a mesh SHALL fail when it would be empty or its arrays do not fit together. Writing a cloud SHALL also fail when a stored position would not be a finite number. Reading a cloud SHALL fail when any of its points cannot be read. An empty result SHALL never be passed on as if it were valid.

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
