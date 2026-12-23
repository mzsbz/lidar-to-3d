# Spec Delta

## MODIFIED Requirements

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
