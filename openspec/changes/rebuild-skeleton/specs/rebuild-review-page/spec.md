# Spec Delta

## Purpose

Defines the page on which the user reviews a rebuild: the parts list on pictures of the scan, scan and rebuild side by side, and the result of the checks, readable offline and on a phone.

## ADDED Requirements

### Requirement: One page that needs nothing else
One command SHALL write `index.html` with its pictures beside it. The page SHALL open from disk, without a server and without the internet, and SHALL refer to nothing outside its folder.

#### Scenario: Offline
- **WHEN** the folder is copied to another place and `index.html` is opened without a network
- **THEN** all text and pictures appear

### Requirement: The page opens with what the user has to decide
The first section of the page SHALL be `Please decide`, with one card for each entry that has a question. A card SHALL show the entry's number as a link to the list, its name, its question, whether it is now built or left out, and a close picture of the scan with a thin frame around its place and its surroundings. The picture SHALL be taken from the side from which the place is seen best, unless the list names a side or a box. Without a question the page SHALL NOT have the section.

#### Scenario: Two questions
- **WHEN** two entries of a list have a question
- **THEN** the page begins with two cards, each with the number, the name, the question, what the list says now and its own picture with the place framed

#### Scenario: A thing inside a chamber
- **WHEN** an entry with a question is hidden from all five sides
- **THEN** its picture starts inside the building, in front of its place, and shows it

#### Scenario: A side that was chosen
- **WHEN** the entry names a side or a box for its picture
- **THEN** the picture is taken from that side, or shows that box

#### Scenario: No questions
- **WHEN** no entry has a question
- **THEN** the page has no such section and no link to it

### Requirement: The numbers are on the pictures
The page SHALL show straight-on pictures of the scan with the number of each entry at each of its places. Every entry SHALL be marked in at least one picture. One that is hidden in all of them SHALL be marked differently in the view that it faces.

#### Scenario: From the picture to the list
- **WHEN** the user taps the number 12 on a picture
- **THEN** the page shows entry 12 in the list

#### Scenario: Behind a tree
- **WHEN** a window is hidden by a tree in every view
- **THEN** its number is marked as hidden in the view from its side

### Requirement: Close pictures carry the numbers
A picture of a whole side SHALL carry only the numbers of places that no close picture shows. The close pictures SHALL stand under a heading for each region, and the top of the page SHALL link to these headings.

#### Scenario: A window in a close picture
- **WHEN** a close view and the view of the whole side both show a window
- **THEN** its number is on the close picture, and not on the whole side

#### Scenario: Only on the whole side
- **WHEN** a thing is in no close view
- **THEN** its number is on the picture of a whole side

#### Scenario: To a region
- **WHEN** the user taps a region at the top of the page
- **THEN** the page shows the close pictures of that region

### Requirement: The whole list is on the page
The page SHALL show every entry with its number, name, region, count, note, whether it is built or left out, and how clearly the scan shows it. *Partly seen*, *invented* and left-out entries SHALL be recognisable at a glance and not by colour alone.

#### Scenario: Left out
- **WHEN** the user looks for the car
- **THEN** it is in the list, marked as left out

### Requirement: Pictures side by side and the checks
The page SHALL show the scan and the rebuild next to each other for every fixed camera, and the result of every check. Every failure SHALL be shown with its reason, or as open. Thin surfaces of fewer than five squares SHALL be listed apart, as not judged.

#### Scenario: An explained failure
- **WHEN** a region fails with the recorded reason "a tree hides this wall"
- **THEN** the page shows the region, its numbers and that sentence

#### Scenario: A small thin surface
- **WHEN** a thin surface of four squares is off
- **THEN** the page lists it among the small ones with its number of squares, and not as an open failure

### Requirement: It works on a phone
On a screen 390 pixels wide the text SHALL be readable without zooming, the page SHALL NOT scroll sideways as a whole, and the side-by-side pictures SHALL stand one above the other.

#### Scenario: A narrow screen
- **WHEN** the page is opened 390 pixels wide
- **THEN** the page is not wider than the screen, and only the pictures with numbers scroll inside their own frame

### Requirement: It can be published as it is
The command SHALL refuse to finish a page of more than 256 files, with a file above 32 MiB or above 64 MiB in all, and SHALL say which limit was passed. It SHALL NOT send anything anywhere.

#### Scenario: Too large
- **WHEN** the pictures add up to more than 64 MiB
- **THEN** the command fails and names the limit and the size

### Requirement: The scan's makers are credited
The page SHALL name Paiva, Cogima, Dezen-Kempter and Carvalho, the licence CC BY 4.0 and the address of the scan, and say that the scan was changed.

#### Scenario: The credit
- **WHEN** the page of the church is opened
- **THEN** the four names, the licence and `https://doi.org/10.5281/zenodo.2609498` are on it
