# Spec Delta

## ADDED Requirements

### Requirement: A region may have several files
The script of a region MAY be divided into files in a folder that belongs to the region. The rules for a region's script SHALL hold for these files as well. No other region and no file of the kit SHALL read them.

#### Scenario: Another region reads one
- **WHEN** the script of the towers imports a file of the front's folder
- **THEN** the project's tests fail and name both regions

#### Scenario: One of them reads another region
- **WHEN** a file of the front's folder imports the script of the towers
- **THEN** the project's tests fail and name both regions

#### Scenario: The kit reads one
- **WHEN** a file of the kit imports a file of the front's folder
- **THEN** the project's tests fail and name the file of the kit and the region
