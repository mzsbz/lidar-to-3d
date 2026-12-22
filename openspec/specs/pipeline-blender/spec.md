# pipeline-blender Specification

## Purpose

Defines how the project runs Blender: always the same way, without a display or the user's own Blender settings, and with every failure reported together with what Blender said.

## Requirements

### Requirement: Blender runs the same way everywhere
Every script the project runs in Blender SHALL run without a display, without the user's Blender settings and add-ons, and so that an error in the script makes Blender fail. Arguments SHALL reach the script unchanged.

#### Scenario: Arguments with spaces and dashes
- **WHEN** a script is run with the arguments `my church.ply` and `-1.5`
- **THEN** the script receives exactly those two arguments

### Requirement: A failing script is an error that shows Blender's output
When a script fails or Blender stops abnormally, the caller SHALL get an error that names the script and contains everything Blender printed, including the script's traceback. A failure SHALL never pass as success.

#### Scenario: The script raises
- **WHEN** a script raises an exception
- **THEN** the error contains the script's name, the exception's message and the line it came from

#### Scenario: The script does not exist
- **WHEN** the script file does not exist
- **THEN** the caller gets an error and not an empty success

### Requirement: Missing Blender is explained
When the `blender` command cannot be found, the error SHALL say so and say that the project's development shell provides it.

#### Scenario: No Blender
- **WHEN** a script is run where `blender` is not on the path
- **THEN** the message says that Blender was not found and where it comes from, without a Python traceback for the user
