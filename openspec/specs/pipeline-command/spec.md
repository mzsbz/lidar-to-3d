# pipeline-command Specification

## Purpose

Defines the one command that turns a scan into a model: what the user can ask for, which input is refused before any work starts, and what a run leaves behind when it succeeds, fails or is interrupted.

## Requirements

### Requirement: One command turns a scan into a model
The project SHALL install a command `lidar-to-3d <scan.ply> -o <model>` that runs ingest, meshing, texturing and export in that order, names each stage as it starts, and exits 0 only when the model is written. When the scan has no colours, or every point used is exactly black, it SHALL skip texturing and say so.

#### Scenario: All stages succeed
- **WHEN** the command runs on a scan and every stage succeeds
- **THEN** the model is at the path given with `-o`, its path is printed, and the exit code is 0

#### Scenario: A scan without colours
- **WHEN** ingest writes no colour cloud
- **THEN** texturing does not run, the command says that the model will be plain grey, and export gets the mesh

#### Scenario: Every point is black
- **WHEN** the command runs on a scan whose colours are all 0
- **THEN** it says that the scan counts as one without colours, and texturing does not run

#### Scenario: Help
- **WHEN** the user runs `lidar-to-3d --help`
- **THEN** it shows the scan, the output and every option, each with a short text on what it does

### Requirement: The output's extension chooses the format
The command SHALL write GLB for an output ending in `.glb`, FBX for one ending in `.fbx` and OBJ for one ending in `.obj`, in upper or lower case. It SHALL refuse any other extension.

#### Scenario: Unknown extension
- **WHEN** the output is `church.stl`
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

### Requirement: The user can set the detail
The option `--detail METRES` SHALL set the width of the cubes the working cloud is thinned to. It SHALL be a finite number above zero. Without it the detail follows the size of the scan.

#### Scenario: Not a usable detail
- **WHEN** the detail is 0, negative, `nan` or `inf`
- **THEN** the command refuses it before any work starts and names the value

### Requirement: The user can set the number of triangles
The option `--triangles COUNT` SHALL set about how many triangles the mesh has. It SHALL be a whole number of at least 100. Without it the number is 1,000,000.

#### Scenario: Another number
- **WHEN** the user passes `--triangles 200000`
- **THEN** meshing gets 200,000 as its target

#### Scenario: Not a usable number
- **WHEN** the number is 99, 0, negative, `1.5` or a word
- **THEN** the command refuses it before any work starts and names the value

#### Scenario: Help
- **WHEN** the user runs `lidar-to-3d --help`
- **THEN** the option's text gives the default and says that a surface with fewer triangles stays as it is

### Requirement: The user can set the size of the colour image
The option `--texture-size PIXELS` SHALL set the width and height of the colour image. It SHALL be a whole number from 512 to 16384. Without it the size is 8192.

#### Scenario: Another size
- **WHEN** the user passes `--texture-size 4096`
- **THEN** texturing gets 4096 as the size of the image

#### Scenario: Not a usable size
- **WHEN** the size is 511, 16385, 0, negative, `1.5` or a word
- **THEN** the command refuses it before any work starts and names the value

#### Scenario: A scan without colours
- **WHEN** the user passes the option for a scan that has no colours
- **THEN** the run skips texturing as it does without the option

#### Scenario: Help
- **WHEN** the user runs `lidar-to-3d --help`
- **THEN** the option's text gives the default, the smallest and the largest size

### Requirement: The user can ask for a model near zero
The option `--move-to-origin` SHALL ask for a model that stays near zero, with the offset in a file next to it, instead of one that stands at the scan's coordinates. An OBJ cannot carry its place, so it SHALL be treated that way with or without the option.

#### Scenario: Help
- **WHEN** the user runs `lidar-to-3d --help`
- **THEN** the option's text says what it does to a GLB or FBX, and that an OBJ always stays near zero and always gets the offset file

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

### Requirement: Existing files are never overwritten
The command SHALL refuse to start when any file the model could consist of already exists. For OBJ that includes the material, image and offset files next to it, the image also when the scan has no colours. For GLB and FBX it includes the offset file only with `--move-to-origin`. A file that appears during the run at the path of one of the model's files SHALL make the run fail and SHALL stay unchanged.

#### Scenario: The model exists
- **WHEN** `church.glb` exists and is given as the output
- **THEN** the command refuses, names the file, and leaves it unchanged

#### Scenario: Only a companion file exists
- **WHEN** the output is `church.obj` and an unrelated `church.png` is in the same folder
- **THEN** the command refuses, names `church.png`, and leaves it unchanged

#### Scenario: An offset file exists that the run would write
- **WHEN** `church.offset.json` exists and the output is `church.obj`, or `church.glb` with `--move-to-origin`
- **THEN** the command refuses, names `church.offset.json`, and leaves it unchanged

#### Scenario: An offset file exists that the run would not write
- **WHEN** `church.offset.json` exists and the output is `church.glb` or `church.fbx` without `--move-to-origin`
- **THEN** the run starts, and the file stays unchanged

#### Scenario: A file appears during the run
- **WHEN** another program creates `church.png` while a run for a textured `church.obj` is under way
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

### Requirement: A run stops at the first stage that is not built
While a stage is not built, a run SHALL do the stages before it, then stop, say which stage is not built and that no model was written, and exit 1. It SHALL NOT write a placeholder that could be taken for a model.

#### Scenario: The next stage is not built
- **WHEN** the command runs on a valid scan with colours while texturing is built and export is not
- **THEN** ingest, meshing and texturing run, and the command then says that the export stage is not built yet and that no model was written
- **AND** it exits 1 and the output path does not exist

#### Scenario: A scan without colours
- **WHEN** the command runs on a valid scan without colours while export is not built
- **THEN** ingest and meshing run, texturing is skipped, and the command says that the export stage is not built yet

#### Scenario: The mesh can be looked at
- **WHEN** such a run has `--keep-work`
- **THEN** the kept folder holds the mesh next to the clouds, and the textured mesh if the scan has colours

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
