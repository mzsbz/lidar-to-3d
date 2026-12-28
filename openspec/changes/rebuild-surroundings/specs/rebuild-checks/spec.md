# Spec Delta

## ADDED Requirements

### Requirement: A reason can say how far it reaches
A reason for a distance SHALL be able to name the largest median that it excuses. Above that the failure SHALL count as open. Without such a number a reason SHALL hold as before.

#### Scenario: Uneven grass
- **WHEN** a lawn has a median of 1.8 cm and its reason reaches to 2.5 cm
- **THEN** the check succeeds, and the report shows the median, the reason and how far it reaches

#### Scenario: A lawn at the wrong height
- **WHEN** the same lawn is built 10 cm too high
- **THEN** the check fails, and the report says that the reason does not reach that far

#### Scenario: A number that excuses nothing
- **WHEN** a reason reaches to 1 cm or less, which is no failure
- **THEN** the file is refused, and the message names the entry
