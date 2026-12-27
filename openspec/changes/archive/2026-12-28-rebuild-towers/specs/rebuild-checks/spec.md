# Spec Delta

## ADDED Requirements

### Requirement: Distance for each thing
The check SHALL also measure the distance for each built thing of an entry, over the scan's points for which that thing is the nearest surface. A thing that is *seen* or *partly seen* and has at least 100 such points SHALL fail when their median is more than 1 cm.

#### Scenario: A small thing in a large region
- **WHEN** a thing with 1 % of its region's points stands 3 cm too far to one side, and all else is right
- **THEN** the region passes and the thing fails, and the report names it with its entry

#### Scenario: One of two is wrong
- **WHEN** an entry has two things and only the second one is 3 cm off
- **THEN** the second one fails and the first one passes

#### Scenario: Few points
- **WHEN** a thing has fewer than 100 points
- **THEN** the report lists it with its points, and it does not fail

#### Scenario: Rough and invented things
- **WHEN** a region shows its rough shapes, or a thing is *invented*
- **THEN** no thing of that kind fails because of its distance

### Requirement: A thing's distance can be explained
A failed distance of a thing SHALL count as open until it is fixed or its entry has a reason for it. The report, the command's summary and the review page SHALL show the thing, its median and the reason. The share within 2 cm SHALL be shown and not judged.

#### Scenario: A door that was open in the scan
- **WHEN** a leaf is built closed, the scan shows it open, and its entry has a reason for its distance
- **THEN** the check succeeds, and the report shows the median and the reason

#### Scenario: A reason that nothing needs
- **WHEN** an entry has such a reason and none of its things fails
- **THEN** the report names the reason as not needed
