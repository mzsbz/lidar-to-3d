# Spec Delta

## Purpose

Defines the list of everything the scan of a building shows. It is written before modelling, reviewed by the user and ticked off afterwards, so that nothing is forgotten, invented without notice or left out in silence.

## ADDED Requirements

### Requirement: What an entry says
Each entry SHALL have a number, a name, a region, whether it is built or left out, how clearly the scan shows it (*seen*, *partly seen* or *invented*), and at least one place, given as a box in the frame.

#### Scenario: An entry without a place
- **WHEN** an entry has no place
- **THEN** the list is refused, and the message names the entry's number and what is missing

#### Scenario: A misspelled word
- **WHEN** an entry says that the scan shows it `partly`
- **THEN** the list is refused, and the message names the entry and the three allowed words

### Requirement: Repeated things are one entry
Things of the same kind SHALL be one entry with a place for each of them. Its count SHALL be the number of its places.

#### Scenario: Five windows
- **WHEN** an entry has five places
- **THEN** its count is 5 in the checks and on the page

### Requirement: Numbers are permanent
A number SHALL never be used for something else. The numbers SHALL run from 1 without a gap, and the number of a removed entry SHALL be listed as retired.

#### Scenario: An entry disappears
- **WHEN** entry 12 is deleted and 12 is not listed as retired
- **THEN** the list is refused, and the message names 12

#### Scenario: A number is used twice
- **WHEN** two entries have the number 7
- **THEN** the list is refused, and the message names 7

### Requirement: Left-out things are listed
What the scan shows and the rebuild leaves out SHALL be on the list, marked as left out.

#### Scenario: The car
- **WHEN** the list of the church is read
- **THEN** the car in front of it is an entry that is left out

### Requirement: The user reviews the list before detailed modelling
The list SHALL record the day on which the user reviewed it. Without that day the build SHALL refuse a region that builds parts.

#### Scenario: Not reviewed
- **WHEN** a region builds a part and the list has no day of review
- **THEN** the build stops, and the message says that the user has to review the list first

#### Scenario: Empty regions
- **WHEN** no region builds a part and the list has no day of review
- **THEN** the church file is built from the rough shapes
