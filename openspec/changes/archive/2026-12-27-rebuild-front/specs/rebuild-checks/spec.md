# Spec Delta

## ADDED Requirements

### Requirement: One region can be checked alone
The check SHALL be able to look at one region alone: its entries, its distance and its thin surfaces. It SHALL read only the scan's points near that region, and SHALL say that the result is for one region. It SHALL NOT change the report of the whole church.

#### Scenario: The front alone
- **WHEN** the front is checked alone
- **THEN** its points, its median and its share within 2 cm are the same as in the check of the whole church, and the earlier report of the whole church is unchanged

#### Scenario: A failure in another region
- **WHEN** the front has no failure and the towers have one without a reason
- **THEN** the check of the front succeeds, and the check of the whole church fails

#### Scenario: An unknown region
- **WHEN** a region is asked for that does not exist
- **THEN** the command refuses, and the message lists the five regions
