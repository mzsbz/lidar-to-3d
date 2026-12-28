# Spec Delta

## ADDED Requirements

### Requirement: Single panes of a round window can differ
The builder of round windows SHALL let the caller say for each pane which glass it has and how light it is. Without that, all panes SHALL be alike.

#### Scenario: One light pane
- **WHEN** a round window with three by three panes is asked for, with the middle pane light
- **THEN** in its picture the middle pane is lighter than the eight others

#### Scenario: Nothing is said
- **WHEN** a round window is asked for without a word about its panes
- **THEN** it is the same as before, with one glass for all panes

### Requirement: The edge of a moulding can be crumbled
A builder SHALL make the edge of a cornice crumble at the places that the caller gives, each with its length and depth. The result SHALL be a closed body, and everywhere else the edge SHALL stay as it was.

#### Scenario: One broken place
- **WHEN** a cornice is asked for with one place 30 cm long where 3 cm of the edge are gone
- **THEN** a section there ends up to 3 cm further in, a section 50 cm beside it is unchanged, and the body is closed

#### Scenario: No places
- **WHEN** no place is given
- **THEN** the edge is whole

#### Scenario: Deeper than the edge
- **WHEN** a place is asked for that is deeper than the edge stands out
- **THEN** the build stops, and the message names the depth
