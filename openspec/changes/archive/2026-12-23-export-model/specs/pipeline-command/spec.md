# Spec Delta

## MODIFIED Requirements

### Requirement: The user can ask for a model near zero
The option `--move-to-origin` SHALL ask for a model that stays near zero, with the offset in a file next to it, instead of one that stands at the scan's coordinates. An OBJ cannot carry its place, so it SHALL be treated that way with or without the option.

#### Scenario: Help
- **WHEN** the user runs `lidar-to-3d --help`
- **THEN** the option's text says what it does to a GLB or FBX, that an OBJ always stays near zero and always gets the offset file, and that some programs cannot show a model far from zero properly

### Requirement: Bad input is refused before any work starts
The command SHALL check the scan, the output and the options before it creates a file or starts a stage. A refusal SHALL say in one sentence what is wrong, naming the path or value, and SHALL exit 2.

#### Scenario: Missing scan
- **WHEN** the scan does not exist or is a folder
- **THEN** the command refuses it and names the path

#### Scenario: Not a readable PLY
- **WHEN** the scan is not a PLY file, its header is broken or never ends, or it lists no points with x, y and z
- **THEN** the command refuses it and says which of these is wrong
- **AND** it has read no more than the start of the file

#### Scenario: Points that cannot be used
- **WHEN** the points are not the first element of the file, or one of their properties is a list
- **THEN** the command refuses the scan and says which of these is wrong

#### Scenario: Colours that cannot be used
- **WHEN** the points have only some of red, green and blue, or have them in another type than unsigned 8-bit or 16-bit whole numbers
- **THEN** the command refuses the scan and says which of these is wrong, instead of treating the colours as missing

#### Scenario: Output folder missing
- **WHEN** the folder of the output does not exist or cannot be written to
- **THEN** the command refuses it, names the folder, and does not create it

#### Scenario: An FBX without Blender
- **WHEN** the output is `church.fbx` and the `blender` command cannot be found
- **THEN** the command refuses it, says where Blender comes from, and that a GLB or OBJ does not need it

### Requirement: Existing files are never overwritten
The command SHALL refuse to start when any file the model could consist of already exists. For OBJ that includes the material, image and offset files next to it, the image also when the scan has no colours. For GLB and FBX it includes the offset file only with `--move-to-origin`. A file that appears during the run at the path of one of the model's files SHALL make the run fail and SHALL stay unchanged.

#### Scenario: The model exists
- **WHEN** `church.glb` exists and is given as the output
- **THEN** the command refuses, names the file, and leaves it unchanged

#### Scenario: Only a companion file exists
- **WHEN** the output is `church.obj` and an unrelated `church.jpg` is in the same folder
- **THEN** the command refuses, names `church.jpg`, and leaves it unchanged

#### Scenario: An offset file exists that the run would write
- **WHEN** `church.offset.json` exists and the output is `church.obj`, or `church.glb` with `--move-to-origin`
- **THEN** the command refuses, names `church.offset.json`, and leaves it unchanged

#### Scenario: An offset file exists that the run would not write
- **WHEN** `church.offset.json` exists and the output is `church.glb` or `church.fbx` without `--move-to-origin`
- **THEN** the run starts, and the file stays unchanged

#### Scenario: A file appears during the run
- **WHEN** another program creates `church.jpg` while a run for a textured `church.obj` is under way
- **THEN** the run fails, names `church.jpg`, leaves it unchanged, and places no file of the model

### Requirement: A failed run is explained
When a run fails for a reason the program foresees, the command SHALL name the stage, say what went wrong without a Python traceback, and exit 1.

#### Scenario: A Blender script fails
- **WHEN** a script fails with an error in Blender during a stage
- **THEN** the message names the stage and includes what Blender printed

#### Scenario: The disk is full
- **WHEN** ingest cannot write a file because the disk is full
- **THEN** the message names the stage and the file, and gives the system's reason

#### Scenario: The scan cannot be read any more
- **WHEN** the system reports an error while ingest reads the scan
- **THEN** the message names the stage and the scan, and gives the system's reason

#### Scenario: The disk is full at the end
- **WHEN** export cannot write a file of the model because the disk is full
- **THEN** the message names the export stage and says that no space is left

### Requirement: The working folder is temporary unless kept
A run SHALL keep its intermediate files in a new folder next to the output and remove it at the end, also after a failure or Ctrl-C. With `--keep-work` the folder SHALL stay in all of these cases, and the command SHALL print its path. When the folder cannot be removed, the command SHALL say so with its path and the reason, and SHALL otherwise end as it would have.

#### Scenario: Default
- **WHEN** a run ends in any of these ways without `--keep-work`
- **THEN** nothing but a finished model is left next to the output

#### Scenario: Kept after a failure
- **WHEN** meshing fails in a run with `--keep-work`
- **THEN** the folder still holds the clouds ingest wrote, and its path is printed

#### Scenario: Run twice
- **WHEN** two runs keep their folders for the same output name
- **THEN** each has its own folder

#### Scenario: The folder cannot be removed after a success
- **WHEN** the model is in place and the system refuses to delete the folder
- **THEN** the command says where the folder is and why it is still there, says that the model is ready, shows no traceback, and exits 0

#### Scenario: The folder cannot be removed after a failure
- **WHEN** a stage has failed and the system refuses to delete the folder
- **THEN** the command shows both the stage's failure and where the folder is, and exits 1

#### Scenario: Kept after a success
- **WHEN** a run with `--keep-work` succeeds
- **THEN** the folder holds the clouds, the mesh and, if the scan has colours, the textured mesh, and nothing else

## REMOVED Requirements

### Requirement: A run stops at the first stage that is not built
**Reason**: Every stage is built with this change, so no run can end that way.
**Migration**: None. A run now ends with a model or with the failure of a stage. What a kept working folder holds is part of "The working folder is temporary unless kept".
