# Spec Delta

## MODIFIED Requirements

### Requirement: The user reviews the list before detailed modelling
The list SHALL record the day on which the user reviewed it. A later correction SHALL NOT remove or move that day. Only a new approval by the user SHALL change it. Without that day the build SHALL refuse a region that builds parts.

#### Scenario: Not reviewed
- **WHEN** a region builds a part and the list has no day of review
- **THEN** the build stops, and the message says that the user has to review the list first

#### Scenario: Empty regions
- **WHEN** no region builds a part and the list has no day of review
- **THEN** the church file is built from the rough shapes

#### Scenario: A correction after the review
- **WHEN** an entry is corrected after the user's review
- **THEN** the day of the review is unchanged, regions may still build, and the page shows the user the corrected entry and asks for a new approval
