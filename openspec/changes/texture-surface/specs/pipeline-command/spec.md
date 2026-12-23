# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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
