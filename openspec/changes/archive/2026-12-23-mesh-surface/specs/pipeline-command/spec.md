# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: A run stops at the first stage that is not built
While a stage is not built, a run SHALL do the stages before it, then stop, say which stage is not built and that no model was written, and exit 1. It SHALL NOT write a placeholder that could be taken for a model.

#### Scenario: The next stage is not built
- **WHEN** the command runs on a valid scan with colours while meshing is built and texturing is not
- **THEN** ingest and meshing run, and the command then says that the texturing stage is not built yet and that no model was written
- **AND** it exits 1 and the output path does not exist

#### Scenario: A scan without colours
- **WHEN** the command runs on a valid scan without colours while export is not built
- **THEN** ingest and meshing run, texturing is skipped, and the command says that the export stage is not built yet

#### Scenario: The mesh can be looked at
- **WHEN** such a run has `--keep-work`
- **THEN** the kept folder holds the mesh next to the clouds
