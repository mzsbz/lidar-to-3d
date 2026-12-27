# rebuild-checks Specification

## Purpose

Defines how a rebuild is compared with the parts list and the scan. It exists because the distance to the scan alone missed a missing lightning conductor and a wrong ledge.

## Requirements

### Requirement: The parts list is ticked off
For each entry to be built the check SHALL find as many things in the church file as the entry has places, each matched to its own place. The middle SHALL be within 10 cm along each axis, and each side's length within 10 cm or 10 %, whichever is more. An entry MAY state a wider tolerance.

#### Scenario: A missing conductor
- **WHEN** the entry of a lightning conductor has no part in the file
- **THEN** the entry fails as missing

#### Scenario: A bell in the wrong place
- **WHEN** a bell hangs 50 cm too far forward
- **THEN** the entry fails as misplaced, and the report says by how much and in which direction

#### Scenario: A wider tolerance
- **WHEN** an entry states a tolerance of 50 cm and its thing is 30 cm off
- **THEN** the entry passes

#### Scenario: A forgotten window
- **WHEN** an entry has five places and the file holds four windows of it
- **THEN** the entry fails and names the empty place

### Requirement: Nothing is built that the list does not know
A part whose number is not on the list, or belongs to an entry that is left out, SHALL fail the check. So SHALL more things than an entry has places.

#### Scenario: The car is built
- **WHEN** a part carries the number of the car, which is left out
- **THEN** the check fails and names the part and the entry

### Requirement: An entry called seen has points
An entry marked *seen* SHALL fail when no 20 cm square of its surface has 20 or more points of the scan.

#### Scenario: Wrongly called seen
- **WHEN** an entry is marked *seen* and the scan has 5 points at its place
- **THEN** the entry fails, and the report says that the scan hardly shows it

### Requirement: Distance for each region
For each region the check SHALL measure the distance from every point of the scan in the region's zone to the nearest surface of the whole church. The median SHALL be at most 1 cm and at least 85 % of the points SHALL be within 2 cm.

#### Scenario: Within the limits
- **WHEN** a region has a median of 0.7 cm and 86 % within 2 cm
- **THEN** it passes

#### Scenario: Something is missing
- **WHEN** 20 % of a region's points belong to a wall that was not built
- **THEN** the region fails, however close the other points are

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

### Requirement: Left-out things do not count
Points at the places of entries that are left out SHALL NOT count in any check of distance.

#### Scenario: A tree in front of a wall
- **WHEN** a tree is on the list as left out and its box holds a third of the points of a region
- **THEN** the region's distance is the same as without the tree

### Requirement: Squares of 20 cm by number of points
The check SHALL divide the surface into squares of 20 cm and count the scan's points in each: from 100 on the square is trusted, from 20 to 99 it is thin, and below 20 it is not measured.

#### Scenario: The borders
- **WHEN** four squares have 100, 99, 20 and 19 points
- **THEN** the first is trusted, the next two are thin and the last is not measured

### Requirement: Thin surfaces are checked on their own
The thin squares of one entry that face the same way SHALL form a thin surface. Their distance SHALL be measured in the direction the surface faces. The surface fails when more than half of its squares are more than 3 cm off.

#### Scenario: A ledge that curves up
- **WHEN** a thinly scanned ledge of more than five squares is up to 13 cm too high near the wall behind it
- **THEN** its thin surface fails, although the region passes

#### Scenario: A flat ledge
- **WHEN** the same ledge follows the scan's points within 2 cm
- **THEN** its thin surface passes

### Requirement: The same files give the same result
The check SHALL give the same result for the same files on every machine, and in whatever order the parts are stored. Where surfaces touch and are equally near to a point, a fixed rule SHALL say which of them the point counts for.

#### Scenario: Parts that touch
- **WHEN** a house whose ledge lies with its back against a wall is checked twice, the second time with its parts in another order
- **THEN** both reports are equal

### Requirement: Small thin surfaces are listed and not judged
A thin surface SHALL make the check fail only when it has five squares or more. A smaller one SHALL be measured in the same way and listed as small in the report.

#### Scenario: Four squares
- **WHEN** a thin surface of four squares in a built region has all four more than 3 cm off, no reason is recorded, and nothing else fails
- **THEN** the report lists it as small with 4 of 4 squares off, and the command succeeds

#### Scenario: Five squares
- **WHEN** a thin surface of five squares in a built region has three of them more than 3 cm off, and no reason is recorded
- **THEN** the surface fails, and so does the command

### Requirement: Scan and rebuild in the same view
The check SHALL make pictures of the scan and of the rebuild from the same fixed cameras, in colour and as plain grey shapes. The cameras SHALL be recorded in git.

#### Scenario: The same camera
- **WHEN** the pictures of a building and of an exact copy of its scan are compared as plain grey shapes
- **THEN** each pair shows the building in the same place

### Requirement: A failure is fixed or explained
In a region that builds parts, a failure SHALL make the check command fail unless a written reason for it is recorded in git. A reason whose failure no longer exists SHALL be reported.

#### Scenario: A reason is given
- **WHEN** a thin surface fails and a reason is recorded for it
- **THEN** the command succeeds, and the report shows the failure with its reason

#### Scenario: No longer needed
- **WHEN** a reason is recorded for an entry that passes
- **THEN** the report says that the reason can be removed

### Requirement: A thing's distance can be explained
A failed distance of a thing SHALL count as open until it is fixed or its entry has a reason for it. The report, the command's summary and the review page SHALL show the thing, its median and the reason. The share within 2 cm SHALL be shown and not judged.

#### Scenario: A door that was open in the scan
- **WHEN** a leaf is built closed, the scan shows it open, and its entry has a reason for its distance
- **THEN** the check succeeds, and the report shows the median and the reason

#### Scenario: A reason that nothing needs
- **WHEN** an entry has such a reason and none of its things fails
- **THEN** the report names the reason as not needed

### Requirement: Rough shapes are measured and not judged
For a region that shows its rough shapes the checks SHALL run and report their numbers, and SHALL NOT make the command fail.

#### Scenario: The skeleton
- **WHEN** all regions are empty and the check runs
- **THEN** the report shows the distances of all five regions as rough, every entry to be built as not built yet, and the command succeeds

### Requirement: One region can be checked alone
The check SHALL be able to look at one region alone: its entries, its distance, the distance of each of its things, and its thin surfaces. It SHALL read only the scan's points near that region, and SHALL say that the result is for one region. It SHALL NOT change the report of the whole church.

#### Scenario: The front alone
- **WHEN** the front is checked alone
- **THEN** its points, its median and its share within 2 cm are the same as in the check of the whole church, and the earlier report of the whole church is unchanged

#### Scenario: A failure in another region
- **WHEN** the front has no failure and the towers have one without a reason
- **THEN** the check of the front succeeds, and the check of the whole church fails

#### Scenario: An unknown region
- **WHEN** a region is asked for that does not exist
- **THEN** the command refuses, and the message lists the five regions
