# Spec Delta

## Purpose

Defines the page on which the user reviews a rebuild: the open questions, the parts list on pictures of the scan, scan and rebuild side by side, and the result of the checks. It is readable offline and on a phone, and it keeps the user's answers.

## ADDED Requirements

### Requirement: One page that needs nothing else
One command SHALL write `index.html` with its pictures beside it. The page SHALL open from disk, without a server and without the internet, and SHALL refer to nothing outside its folder.

#### Scenario: Offline
- **WHEN** the folder is copied to another place and `index.html` is opened without a network
- **THEN** all text and pictures appear

### Requirement: One step at a time
The page SHALL be divided into the steps Decide, one for each region of the building, Compare, Checks and Summary, with Changes before them when it is made with an earlier list, and SHALL show one of them at a time. A bar that stays at the top SHALL lead to every step, show the present one and mark those that are done. Each step SHALL have a plain address such as `#towers`, and the browser's back button SHALL return to the step before. Without script the page SHALL show everything one below the other.

#### Scenario: To a region
- **WHEN** the user taps `Towers` in the bar
- **THEN** only the step of the towers is visible, and the address ends in `#towers`

#### Scenario: Back
- **WHEN** the user goes from `Towers` to `Nave` and presses the browser's back button
- **THEN** the page shows the towers again

#### Scenario: Without script
- **WHEN** the page is opened in a browser that runs no script
- **THEN** every question, picture, entry and check is visible, and no button is shown that would do nothing

### Requirement: The page opens with what the user has to decide
The first step SHALL be `Decide`, or the second after `Changes`, with one card for each entry that has a question. A card SHALL show the entry's number as a link to its entry, its name, its question, whether it is now built or left out, and a close picture of the scan with a thin frame around its place and its surroundings. The picture SHALL be taken from the side from which the place is seen best, unless the list names a side or a box. Without a question the page SHALL NOT have the step.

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
- **THEN** the page has no such step and no link to it

### Requirement: What changed since an earlier list
Given the parts list that the user answered earlier, the page SHALL begin with the step `Changes`, with one card for each entry that is new, that is gone, or whose name, region, action, clearness, note or places changed. A card SHALL show the number, the name, whether the entry is new, now built, now left out, changed or gone, what the list said before and says now, and a close picture of the scan with the place framed. Without an earlier list the page SHALL NOT have the step.

#### Scenario: A changed entry
- **WHEN** entry 3 had another name in the earlier list
- **THEN** its card shows `Changed`, the earlier name, what the list says now, and a picture with its place framed

#### Scenario: Only another place
- **WHEN** only the places of an entry changed
- **THEN** its card says in plain words that only the measured place or size was corrected

#### Scenario: No earlier list
- **WHEN** the page is made without an earlier list
- **THEN** it has no step `Changes` and asks for no approval

#### Scenario: An earlier list that cannot be read
- **WHEN** the file of the earlier list does not exist
- **THEN** the command fails, names the file, and leaves an earlier page as it is

### Requirement: The changes have an order
Cards of new entries SHALL come first, then those that are gone or changed between built and left out, then the others by number, and last the entries that only lost a settled question and changed their note.

#### Scenario: In order
- **WHEN** one entry is new, one is now left out, one has another name, and one only lost its question and the proposal in its note
- **THEN** their cards stand in this order

### Requirement: Changes are judged one after the other
The step `Changes` SHALL show one card at a time like `Decide`, with the answers `Right` and `Something is wrong`, the second with a text field, and one button that accepts all remaining changes. An answer on a card and in the panel of the same entry SHALL be the same answer.

#### Scenario: One by one
- **WHEN** the user taps `Right` on the first card
- **THEN** the answer is kept and the next card that is open appears

#### Scenario: Accept the rest
- **WHEN** one of five changes is answered with `Something is wrong` and the user accepts all remaining changes
- **THEN** the other four are right, and the first keeps its answer

### Requirement: The user approves the list
After the last change and in the `Summary` a page with an earlier list SHALL ask for one approval, `I approve this list` or `Not yet`, the second with a text field. The answer SHALL be kept with the version of the list that it was given for. An approval of another version SHALL NOT count, and the page SHALL say so.

#### Scenario: Approved
- **WHEN** the user taps `I approve this list`
- **THEN** the answer is kept with the version of this list, and the summary shows it

#### Scenario: Another version
- **WHEN** the kept approval was given for another version of the list
- **THEN** the approval is still open, the page says that an earlier version was approved, and a new approval does not overwrite the old one

### Requirement: Answers to an earlier list are judged by what changed
Given the earlier list, an answer to it SHALL stay valid as long as its own entry, question or region did not change. An answer to an entry that changed SHALL NOT count, and the entry's line and panel SHALL say that it has changed since. A region with such an entry SHALL lose its tick until every change in it is judged or the region is answered again.

#### Scenario: Not changed
- **WHEN** the user marked an entry as wrong for the earlier list and it did not change
- **THEN** the answer counts, without any remark

#### Scenario: Changed since
- **WHEN** the user marked an entry as wrong for the earlier list and it changed
- **THEN** its line says so, its panel shows the old answer as given before the change, and it waits for a new answer

#### Scenario: The tick of a region
- **WHEN** a region was complete for the earlier list and one of its entries changed
- **THEN** the region has no tick, and has it again once that change is judged

### Requirement: Old answers are kept
A new answer to something that changed SHALL NOT overwrite the old one. The `Summary` SHALL show old answers under a heading of their own, and answers to questions that are settled under another.

#### Scenario: Both are kept
- **WHEN** the user answers a changed entry again
- **THEN** the database holds the old answer unchanged and the new one in a document of its own

#### Scenario: A settled question
- **WHEN** the user answered a question that the list no longer asks
- **THEN** the answer is in the summary under `Settled questions`

### Requirement: Questions are answered one after the other
The step `Decide` SHALL show one question at a time, with how many there are, and the answers `As recommended` and `Something else`, the second with a text field. After `As recommended` the next open question SHALL appear by itself. One button SHALL accept all remaining recommendations, and SHALL leave the questions that are already answered as they are. On a screen of 390 by 844 pixels the picture, the question and the buttons SHALL fit without scrolling.

#### Scenario: As recommended
- **WHEN** the user taps `As recommended` at the first of three questions
- **THEN** the answer is kept and the second question appears

#### Scenario: A second thought
- **WHEN** the user taps `As recommended` and at once `Something else`, or takes the answer back
- **THEN** the page stays on this question

#### Scenario: Something else
- **WHEN** the user taps `Something else` and writes "a hatch"
- **THEN** the question stays, and the answer is kept with that text

#### Scenario: All that remain
- **WHEN** one of three questions is answered with `Something else` and the user accepts all remaining recommendations
- **THEN** the other two are answered as recommended, and the first keeps its answer

#### Scenario: On one screen
- **WHEN** a question of 200 characters is shown on a screen of 390 by 844 pixels
- **THEN** its picture, its text and all its buttons are within the screen

### Requirement: The numbers are on the pictures
The page SHALL show straight-on pictures of the scan with the number of each entry at each of its places. Every entry SHALL be marked in at least one picture. One that is hidden in all of them SHALL be marked differently in the view that it faces. Numbers SHALL NOT cover each other, neither where a picture fits a phone nor where it is enlarged. Where a picture fits a phone, a number without room near its place SHALL be a dot, and at least the enlarged picture SHALL show every number.

#### Scenario: From the picture to the entry
- **WHEN** the user taps the number 12 on a picture
- **THEN** a panel at the bottom of the screen shows entry 12, and its number stays visible in the picture

#### Scenario: Behind a tree
- **WHEN** a window is hidden by a tree in every view
- **THEN** its number is marked as hidden in the view from its side

#### Scenario: Too many for a phone
- **WHEN** thirty things stand close together on a picture that fits a phone
- **THEN** those without room near their place are dots that open their entries too, and the enlarged picture shows all thirty numbers

### Requirement: Close pictures carry the numbers
The step of a region SHALL show the close pictures of that region. A place that no close picture shows SHALL be numbered on a picture of a whole side, which stands in the step of the entry's region with the numbers of that region only. A whole side without such a number SHALL be left out.

#### Scenario: A window in a close picture
- **WHEN** a close view and the view of the whole side both show a window
- **THEN** its number is on the close picture, and not on the whole side

#### Scenario: Only on the whole side
- **WHEN** a thing of the nave is in no close view
- **THEN** its number is on the picture of a whole side in the step of the nave

### Requirement: One picture of a region at a time
The step of a region SHALL show one picture at a time, to swipe or to step through with buttons and arrow keys, and below it only the entries whose numbers are in this picture. A picture SHALL first fit the width of the screen, and a button SHALL enlarge it to scroll inside its own frame.

#### Scenario: The next picture
- **WHEN** the user swipes to the next picture, presses `Next` or presses the right arrow key
- **THEN** that picture and its entries are shown

#### Scenario: Enlarged
- **WHEN** the user enlarges a picture on a phone
- **THEN** it scrolls inside its frame, and the page is not wider than the screen

### Requirement: Every entry and every region can be judged
The panel of an entry SHALL show its name, its note, how clearly the scan shows it and whether it is built or left out, and offer `Right` and `Wrong`, the second with a text field. Nobody SHALL have to judge each entry. Every region SHALL end with its own decision, `This part is complete` or `Something is missing or wrong`, the second with a text field.

#### Scenario: A wrong entry
- **WHEN** the user taps `Wrong` in the panel of an entry and writes what is wrong
- **THEN** the answer is kept with the entry's number, name and text

#### Scenario: A complete region
- **WHEN** the user taps `This part is complete` in the step of the towers
- **THEN** the bar shows the towers as done, whether or not their entries were judged

### Requirement: Answers are not lost
The page SHALL keep every answer in the browser. Published as a private artifact, it SHALL also keep them in the artifact's database, one document for each answer in the collection `answers`, where Claude reads them. It SHALL accept answers before it knows whether there is a database. Of two answers to the same thing the newer SHALL win. The page SHALL say whether the answers are saved, saved only on this device, or not saved.

#### Scenario: Reloaded
- **WHEN** the user answers a question and opens the page again
- **THEN** the answer is still there

#### Scenario: A database that comes late
- **WHEN** the user answers a question before the database is ready, and the database holds an older answer to it and an answer to another one
- **THEN** both answers are shown, the user's own is saved in the database, and the page says `Saved`

#### Scenario: No database
- **WHEN** the page is told that there is no database
- **THEN** it keeps the answers in the browser and says `Saved only on this device`

#### Scenario: A database that refuses
- **WHEN** writing to the database fails
- **THEN** the answer stays, the page says `Saved only on this device`, and it tries again

#### Scenario: Neither
- **WHEN** there is no database and the browser refuses to keep anything
- **THEN** the page works and says `Not saved`

#### Scenario: Changed and taken back
- **WHEN** the user changes an answer and then takes it back
- **THEN** the database first holds the new answer and then none

### Requirement: What arrives does not disturb
An answer that arrives from elsewhere SHALL NOT change a text field that the user is writing in. The page SHALL show saved text as text only, never as markup.

#### Scenario: While writing
- **WHEN** a newer text for the same answer arrives from another device while the user is writing in its field
- **THEN** the field keeps what the user wrote, and that text is saved as the newest

#### Scenario: Text with markup
- **WHEN** a saved text contains `<img onerror=...>`
- **THEN** the page shows these characters and runs nothing

### Requirement: The answers at a glance
The step `Summary` SHALL list what is open and what is answered, each answer with its number, name and text and a link back to it. One button SHALL put all answers on the clipboard as plain text. When the browser refuses, the page SHALL show the same text selected.

#### Scenario: Copied
- **WHEN** the user presses `Copy my answers`
- **THEN** the clipboard holds every answer with its number, name, choice and text

#### Scenario: The clipboard is refused
- **WHEN** the browser does not let the page write to the clipboard
- **THEN** the page shows the text in a field, selected

### Requirement: The whole list is on the page
The page SHALL show every entry with its number, name, region, count, note, whether it is built or left out, and how clearly the scan shows it. *Partly seen*, *invented* and left-out entries SHALL be recognisable at a glance and not by colour alone.

#### Scenario: Left out
- **WHEN** the user looks for the car
- **THEN** it is in the list, marked as left out

### Requirement: Pictures side by side and the checks
The page SHALL show the scan and the rebuild next to each other for every fixed camera, one camera at a time, in colour or in grey, and the result of every check, the short result first and long tables folded. Every failure SHALL be shown with its reason, or as open. Thin surfaces of fewer than five squares SHALL be listed apart, as not judged.

#### Scenario: Colour or grey
- **WHEN** the user switches from colour to grey
- **THEN** both pictures of the camera are grey, also at the next camera

#### Scenario: An explained failure
- **WHEN** a region fails with the recorded reason "a tree hides this wall"
- **THEN** the page shows the region, its numbers and that sentence

#### Scenario: A small thin surface
- **WHEN** a thin surface of four squares is off
- **THEN** the page lists it among the small ones with its number of squares, and not as an open failure

### Requirement: It works on a phone
On a screen 390 pixels wide the text SHALL be readable without zooming, the page SHALL NOT scroll sideways as a whole, and the side-by-side pictures SHALL stand one above the other. Everything to tap SHALL be at least 44 pixels high and wide, but for the numbers on a picture and links within a sentence. A tap beside a number SHALL count for the nearest one.

#### Scenario: A narrow screen
- **WHEN** the page is opened 390 pixels wide
- **THEN** no step is wider than the screen, and only the bar, the row of pictures and an enlarged picture scroll sideways, each within itself

#### Scenario: Large enough for a finger
- **WHEN** any step or the panel of an entry is shown on a screen 390 pixels wide
- **THEN** every button and link in it is at least 44 pixels high and wide, and a tap 10 pixels beside a number opens its entry

#### Scenario: Light and dark
- **WHEN** the browser prefers dark, or whoever shows the page sets `data-theme` on it to light or dark
- **THEN** the page follows, and `data-theme` counts more than the browser

### Requirement: It can be published as it is
The command SHALL refuse to finish a page of more than 256 files, with a file above 32 MiB or above 64 MiB in all, and SHALL say which limit was passed. The command SHALL NOT send anything anywhere, and the page SHALL send nothing but the answers, and these only to the database of the artifact that it is shown in.

#### Scenario: Too large
- **WHEN** the pictures add up to more than 64 MiB
- **THEN** the command fails and names the limit and the size

### Requirement: The scan's makers are credited
The page SHALL name Paiva, Cogima, Dezen-Kempter and Carvalho, the licence CC BY 4.0 and the address of the scan, and say that the scan was changed.

#### Scenario: The credit
- **WHEN** the page of the church is opened
- **THEN** the four names, the licence and `https://doi.org/10.5281/zenodo.2609498` are on it
