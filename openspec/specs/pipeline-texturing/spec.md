# pipeline-texturing Specification

## Purpose

Defines how the mesh gets the scan's colours: which colour each place shows, how the image is used, what happens when unwrapping fails, what the user learns on the way, and what stops the stage.

## Requirements

### Requirement: Every place shows the colour of the nearest scanned point
Each pixel that lies on the surface SHALL have exactly the 8-bit colour of the point of the colour cloud that is nearest to the middle of the pixel on the surface. This SHALL hold for surface that closes a gap as well.

#### Scenario: Four colours
- **WHEN** a rectangle was scanned with another colour in each quarter
- **THEN** each quarter of the textured mesh shows its own colour, neither mirrored nor turned

#### Scenario: A closed gap
- **WHEN** a part of the surface closes a gap and has no points of its own
- **THEN** it has the colours of the points around it, and is neither grey nor black

#### Scenario: A point without a colour
- **WHEN** the scan has a point that is exactly black among points with colours
- **THEN** its place has the colour of the nearest point that has one, and no pixel is black

#### Scenario: Points further apart than a pixel
- **WHEN** a scan has a point every 10 cm and a pixel covers 1 mm
- **THEN** the area around each point has that point's colour, without blending

### Requirement: No seams show
The colour SHALL reach past the edge of every patch, so that a viewer that blends neighbouring pixels never mixes in the colour of another patch. Pixels far from every patch SHALL have the average colour of the surface. When the image is too small for this, the run SHALL say so and name `--texture-size` and `--triangles`.

#### Scenario: Blending at an edge
- **WHEN** the image is read at a place on the edge of a patch by blending the four nearest pixels
- **THEN** none of the four belongs to another patch

#### Scenario: Very small patches
- **WHEN** a patch is so small that it covers the middle of no pixel
- **THEN** the pixel it lies on has the colour of that patch's place, unless another patch covers that pixel

#### Scenario: Too small an image
- **WHEN** the image is so small for the surface that patches can lie less than two pixels apart
- **THEN** the run goes on, and says that colours of neighbouring patches can run together and what helps

### Requirement: The image is used evenly and well
Every part of the surface SHALL get about the same number of pixels per area, as far as laying it flat allows. No patch SHALL grow so large that it keeps the rest of the image empty.

#### Scenario: The sample scan
- **WHEN** the sample scan is textured with the default options
- **THEN** at least 64 % of the image is covered, and half of the surface has pixels of at most 1.1 cm

#### Scenario: A long, narrow scan
- **WHEN** a scan of a rough street, 1000 m long and 10 m wide, is textured
- **THEN** at least 40 % of the image is covered

### Requirement: The image has exactly the size asked for
The colour image SHALL be a square with the width in pixels that the user asked for, whatever size the unwrapping came out at.

#### Scenario: Default
- **WHEN** no size is given
- **THEN** the image is 8192 x 8192 pixels

#### Scenario: An uneven number
- **WHEN** the size is 5000
- **THEN** the image is 5000 x 5000 pixels, and every colour is in its place

### Requirement: The shape does not change
The textured mesh SHALL have the same triangles as the mesh, in the same order, with their corners in the same order and at exactly the same positions.

#### Scenario: Compared with the mesh
- **WHEN** the textured mesh is read and its positions are taken in single precision
- **THEN** every triangle has the three positions it has in the mesh, to the last digit

### Requirement: Every triangle has usable UVs
Every corner of every triangle SHALL have UVs from 0 to 1. A triangle too small to be laid flat SHALL get the place of a triangle next to it. A mesh whose triangles all have no area SHALL stop the run with a message.

#### Scenario: Triangles without area
- **WHEN** a mesh has a triangle that names a corner twice, one with all corners in one place, and one whose corners lie on a line
- **THEN** the run succeeds, all three are still there, and each has the UVs of a place on the surface near it

#### Scenario: Any size
- **WHEN** the same shape is textured at its size, at a thousandth of it and at a hundred times it
- **THEN** each time at least 40 % of the image is covered

#### Scenario: A very small scan
- **WHEN** a scan of an object a few millimetres wide, with points spaced to match, runs through the command
- **THEN** the textured mesh shows its colours in the right places

### Requirement: Unwrapping falls back when it hangs or fails
Unwrapping SHALL have a time limit that grows with the number of triangles. When the first method exceeds it, breaks down or gives an unusable result, a second method SHALL unwrap the same mesh. The run SHALL then say why and that the texture is less sharp. The second method SHALL have a time limit as well, and the run SHALL stop with a message when it fails too.

#### Scenario: The first method hangs
- **WHEN** the first method does not return within the limit
- **THEN** its process is ended, the second method unwraps, the run says so, and the result meets every other requirement here except the figures for the sample scan and for a long scan

#### Scenario: The first method crashes
- **WHEN** the process of the first method is ended by a signal
- **THEN** the second method unwraps, and the run says so

#### Scenario: Both fail
- **WHEN** the second method fails or exceeds its limit as well
- **THEN** the run stops, names the texturing stage and the reason, and exits 1

#### Scenario: An ordinary run
- **WHEN** the sample scan is textured
- **THEN** the first method finishes within a fifth of its limit, and the run mentions no fallback

### Requirement: Blender is needed only for the fallback
Texturing SHALL work without Blender as long as the first method of unwrapping succeeds.

#### Scenario: No Blender
- **WHEN** a scan is textured where `blender` is not on the path, and the first method succeeds
- **THEN** the textured mesh is complete, without a remark

#### Scenario: No Blender for the fallback
- **WHEN** the first method fails there
- **THEN** the run stops with the reason, and says that Blender was not found and where it comes from

### Requirement: The user learns how sharp the texture is
Texturing SHALL say what it is doing as each long step starts, and at the end the size of the image and how much of the surface one pixel covers, in metres with three significant digits. Output of the programs it uses SHALL NOT appear.

#### Scenario: Output of an ordinary run
- **WHEN** texturing succeeds
- **THEN** the user sees these lines and no warning from a library

### Requirement: An incomplete textured mesh is not handed over
Texturing SHALL stop with a message when a file could not be written completely, also when the library that writes it reports no error.

#### Scenario: The disk is full
- **WHEN** there is no room for a temporary file, the image, the OBJ or the MTL
- **THEN** the run stops, names the file and gives the system's reason, or says that the file is incomplete

### Requirement: Texturing fits into the memory
On the sample scan with the default options, all processes of texturing together SHALL stay under 6 GB. At the largest image size they SHALL stay under 10 GB.

#### Scenario: Default size
- **WHEN** the sample scan is textured at 8192 pixels
- **THEN** the peak is below 6 GB

#### Scenario: Largest size
- **WHEN** the sample scan is textured at 16384 pixels
- **THEN** the run succeeds and the peak is below 10 GB

### Requirement: Texturing can be stopped at any moment
Ctrl-C SHALL end texturing within two seconds, whatever it is computing. When texturing ends, for whatever reason, none of its processes SHALL keep running and none of its temporary files SHALL be left.

#### Scenario: Ctrl-C during a long step
- **WHEN** the user presses Ctrl-C while the surface is unwrapped by either method or the pixels are coloured
- **THEN** the command ends as for any Ctrl-C, without a traceback, and no process is left

#### Scenario: The command is killed
- **WHEN** the command itself is killed during one of these steps
- **THEN** the processes it started end by themselves within seconds

#### Scenario: Kept folder
- **WHEN** a run with `--keep-work` ends during or after texturing
- **THEN** the kept folder holds no temporary file of texturing
