# pipeline-command Specification

## Purpose

Defines the one command that turns a scan into a model: what the user can ask for, which input is refused before any work starts, and what a run leaves behind when it succeeds, fails or is interrupted.

## Requirements

### Requirement: One command turns a scan into a model
The project SHALL install a command `lidar-to-3d <scan.ply> -o <model>` that runs ingest, meshing, texturing and export in that order, names each stage as it starts, and exits 0 only when the model is written.

#### Scenario: All stages succeed
- **WHEN** the command runs on a scan and every stage succeeds
- **THEN** the model is at the path given with `-o`, its path is printed, and the exit code is 0

#### Scenario: Help
- **WHEN** the user runs `lidar-to-3d --help`
- **THEN** it shows the scan, the output and every option, each with one line on what it does

### Requirement: The output's extension chooses the format
The command SHALL write GLB for an output ending in `.glb` and OBJ for one ending in `.obj`, in upper or lower case. It SHALL refuse any other extension.

#### Scenario: Unknown extension
- **WHEN** the output is `church.fbx`
- **THEN** the command refuses it and names the extensions it accepts

#### Scenario: Upper case
- **WHEN** the output is `church.GLB`
- **THEN** the format is GLB and the file keeps the name the user gave

### Requirement: The user can crop to a box
The option `--crop XMIN YMIN ZMIN XMAX YMAX ZMAX` SHALL limit the model to that box, given in the scan's own coordinates. Without it the whole scan is used.

#### Scenario: Negative coordinates
- **WHEN** the user passes `--crop -10 -10 0 10 10 5`
- **THEN** the box runs from (-10, -10, 0) to (10, 10, 5)

#### Scenario: Malformed box
- **WHEN** the box does not have six values, a value is not a finite number, or a minimum is not below its maximum
- **THEN** the command refuses it and says which of these is wrong

### Requirement: Bad input is refused before any work starts
The command SHALL check the scan, the output and the options before it creates a file or starts a stage. A refusal SHALL say in one sentence what is wrong, naming the path or value, and SHALL exit 2.

#### Scenario: Missing scan
- **WHEN** the scan does not exist or is a folder
- **THEN** the command refuses it and names the path

#### Scenario: Not a readable PLY
- **WHEN** the scan is not a PLY file, its header is broken or never ends, or it lists no points with x, y and z
- **THEN** the command refuses it and says which of these is wrong
- **AND** it has read no more than the start of the file

#### Scenario: Output folder missing
- **WHEN** the folder of the output does not exist or cannot be written to
- **THEN** the command refuses it, names the folder, and does not create it

### Requirement: Existing files are never overwritten
The command SHALL refuse to start when any file the model consists of already exists. For OBJ that includes the material and image files next to it. A file that appears at one of these paths during the run SHALL make the run fail and SHALL stay unchanged.

#### Scenario: The model exists
- **WHEN** `church.glb` exists and is given as the output
- **THEN** the command refuses, names the file, and leaves it unchanged

#### Scenario: Only a companion file exists
- **WHEN** the output is `church.obj` and an unrelated `church.png` is in the same folder
- **THEN** the command refuses, names `church.png`, and leaves it unchanged

#### Scenario: A file appears during the run
- **WHEN** another program creates `church.png` while a run for `church.obj` is under way
- **THEN** the run fails, names `church.png`, leaves it unchanged, and places no file of the model

### Requirement: The output appears only when it is complete
The model SHALL appear at the output path only after every stage has succeeded. A run that fails or is interrupted with Ctrl-C SHALL leave no file of the model there.

#### Scenario: A stage fails
- **WHEN** a stage fails after others have succeeded
- **THEN** no file of the model exists at the output path

#### Scenario: Ctrl-C
- **WHEN** the user presses Ctrl-C during a run
- **THEN** no file of the model exists at the output path, the command says that it was interrupted, and it exits 130

#### Scenario: Placing the files fails halfway
- **WHEN** an OBJ model's files are being put in place and one of them cannot be
- **THEN** the files already placed are removed

### Requirement: A stage that is not built stops the run
While a stage is not built, a run that reaches it SHALL stop, say which stage is not built and that no model was written, and exit 1. It SHALL NOT write a placeholder that could be taken for a model.

#### Scenario: Ingest is not built
- **WHEN** the command runs on a valid scan before ingest is built
- **THEN** it says that the ingest stage is not built yet and that no model was written
- **AND** it exits 1 and the output path does not exist

### Requirement: A failed run is explained
When a run fails for a reason the program foresees, the command SHALL name the stage, say what went wrong without a Python traceback, and exit 1.

#### Scenario: A Blender script fails
- **WHEN** Blender fails during a stage
- **THEN** the message names the stage and includes what Blender printed

### Requirement: The working folder is temporary unless kept
A run SHALL keep its intermediate files in a new folder next to the output and remove it at the end, also after a failure or Ctrl-C. With `--keep-work` the folder SHALL stay in all of these cases, and the command SHALL print its path.

#### Scenario: Default
- **WHEN** a run ends in any of these ways without `--keep-work`
- **THEN** nothing but a finished model is left next to the output

#### Scenario: Kept after a failure
- **WHEN** meshing fails in a run with `--keep-work`
- **THEN** the folder still holds the clouds ingest wrote, and its path is printed

#### Scenario: Run twice
- **WHEN** two runs keep their folders for the same output name
- **THEN** each has its own folder
