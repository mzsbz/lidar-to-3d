# Spec Delta

## MODIFIED Requirements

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
