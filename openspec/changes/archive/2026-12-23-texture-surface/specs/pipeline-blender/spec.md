# Spec Delta

## ADDED Requirements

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
