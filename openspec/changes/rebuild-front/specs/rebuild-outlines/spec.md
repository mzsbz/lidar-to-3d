# Spec Delta

## MODIFIED Requirements

### Requirement: An outline is no picture
An outline SHALL hold no colour of the scan. It MAY have one tone and one softness of its edge, each a single number for the whole outline, and a stain MAY have one direction in which it runs, *down* or *across*. One smaller than 3 cm along its longer side SHALL be refused, because such grain is invented by the material.

#### Scenario: Grain
- **WHEN** a stain of 2 by 1 cm is recorded
- **THEN** the file is refused, and the message says that marks of this size belong to the material

#### Scenario: A smear that runs sideways
- **WHEN** two equal stains are put on a white wall, one that runs down and one that runs across
- **THEN** the streaks of the first are upright, and those of the second are level

#### Scenario: A direction that makes no sense
- **WHEN** a crack has a direction, or a stain has one that is neither *down* nor *across*
- **THEN** the file is refused, and the message names the outline and what to fix

## ADDED Requirements

### Requirement: A mark without an entry belongs to its wall
A mark that the parts list does not name SHALL be recorded with the entry of the wall that it lies on. Handed over below that wall, it SHALL keep its own *seen*, *partly seen* or *invented*, and the check SHALL NOT count it as a second thing.

#### Scenario: A smear on the front wall
- **WHEN** a smear with the number of the front wall and the mark *partly seen* is handed over below that wall, which is *seen*
- **THEN** the church file marks the smear *partly seen*, and the check finds one thing for the entry of the wall
