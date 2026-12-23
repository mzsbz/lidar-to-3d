# Spec Delta

## MODIFIED Requirements

### Requirement: Every scan is shifted near zero
Ingest SHALL take off a shift of whole metres: the middle of the used points in X and Y, and their lowest point in Z, each rounded to the nearest whole number that single precision holds exactly. Up to 16,777,216 m that is every whole number. Both clouds SHALL record it.

#### Scenario: A scan near zero
- **WHEN** the used points run from -40.3 to 32.6 in X, -43.0 to 29.6 in Y and -54.3 to -24.7 in Z
- **THEN** the shift is -4 -7 -54

#### Scenario: A survey
- **WHEN** the used points run from 500000 to 500080 in X, 4100000 to 4100060 in Y and 812.4 to 840 in Z
- **THEN** the shift is 500040 4100030 812

#### Scenario: Coordinates with a zone number
- **WHEN** the middle of the used points in X is 32500041
- **THEN** the shift in X is 32500040, and a stored position plus the shift is still the position in the scan
