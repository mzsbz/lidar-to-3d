# pipeline-blender Specification

## Purpose

Defines how the project runs Blender: always the same way, without a display or the user's own Blender settings, never for longer than the command that started it, and with every failure explained.

## Requirements

### Requirement: Blender runs the same way everywhere
Every script the project runs in Blender SHALL run without a display, without the user's Blender settings and add-ons, and so that an error in the script makes Blender fail. Arguments SHALL reach the script unchanged.

#### Scenario: Arguments with spaces and dashes
- **WHEN** a script is run with the arguments `my church.ply` and `-1.5`
- **THEN** the script receives exactly those two arguments

### Requirement: A failing script is an error that shows Blender's output
When a script fails or Blender stops abnormally, the caller SHALL get an error that names the script and contains everything Blender printed, including the script's traceback. When a time limit, a lack of memory or a full disk ended the script, the error SHALL give that reason instead of the output. A failure SHALL never pass as success.

#### Scenario: The script raises
- **WHEN** a script raises an exception
- **THEN** the error contains the script's name, the exception's message and the line it came from

#### Scenario: The script does not exist
- **WHEN** the script file does not exist
- **THEN** the caller gets an error and not an empty success

#### Scenario: The disk is full
- **WHEN** a script fails because no space is left on the disk
- **THEN** the error names the script and says in one sentence that the disk is full, without what Blender printed

### Requirement: Missing Blender is explained
When the `blender` command cannot be found, the error SHALL say so and say that the project's development shell provides it.

#### Scenario: No Blender
- **WHEN** a script is run where `blender` is not on the path
- **THEN** the message says that Blender was not found and where it comes from, without a Python traceback for the user

### Requirement: Blender ends with the command
Blender SHALL NOT keep running after the command that started it has ended, whether the command finished, was interrupted or was killed.

#### Scenario: Ctrl-C
- **WHEN** the user presses Ctrl-C while Blender is computing
- **THEN** Blender is gone within two seconds

#### Scenario: The command is killed
- **WHEN** the command is killed while Blender runs a script
- **THEN** Blender ends by itself within seconds

### Requirement: A script can have a time limit
A caller SHALL be able to give a script a time limit. When the script exceeds it, Blender SHALL be ended and the caller SHALL get an error that names the script and the limit.

#### Scenario: A script that never ends
- **WHEN** a script with a limit of 5 seconds runs without end
- **THEN** Blender is ended after 5 seconds, and the caller gets the error

### Requirement: Running out of memory is explained
When the system ends Blender because the memory ran out, the error SHALL say so. The system SHALL choose Blender before the command and other programs.

#### Scenario: The memory runs out
- **WHEN** the system kills Blender during a script
- **THEN** the error says that most likely the memory ran out, and what the user can do
