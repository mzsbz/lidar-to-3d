# Spec Delta

## ADDED Requirements

### Requirement: Paving follows its borders
The kit SHALL have a paving of small set stones in two colours, whose rows follow the lines that the caller gives, such as a border or the outline of a flower. Stones SHALL have about the asked size everywhere, and no two rows SHALL look alike. Joints, missing stones and earth that lies on them SHALL be chosen by the caller.

#### Scenario: A border of light stones
- **WHEN** a paving is asked for with a light border 30 cm wide along a curve
- **THEN** in its picture the light stones lie in rows along the curve, and the grey ones begin beside it without a cut stone row across it

#### Scenario: The size of the stones
- **WHEN** a paving with stones of 6 cm is drawn from above
- **THEN** a square metre shows between 220 and 340 stones, on the plain and in the border

#### Scenario: Beside the scan
- **WHEN** the sample of the paving is drawn
- **THEN** the scan of the same place of the forecourt stands beside it at the same scale
