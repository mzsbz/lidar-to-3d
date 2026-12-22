# Spec Delta

## Purpose

Defines how the working cloud becomes the mesh: which gaps are closed, what is left open or removed, how many triangles remain, which side faces outward, what the user learns on the way, and what stops the stage.

## ADDED Requirements

### Requirement: Small gaps are closed
Meshing SHALL close a gap in the scanned surface when no part of the surface that fills it is further from a point than five times the detail, which is half the limit of ten times the detail.

#### Scenario: A hole below the limit
- **WHEN** a flat, evenly scanned surface has a round hole 9 details wide
- **THEN** the mesh covers the hole completely

#### Scenario: A hole above the limit
- **WHEN** the hole is 12 details wide
- **THEN** the mesh leaves it open

#### Scenario: The limit follows the detail
- **WHEN** the user passes a `--detail` twice as coarse as the default
- **THEN** gaps twice as wide are closed

### Requirement: Larger openings stay open
Meshing SHALL remove surface that no point supports and that does not close a small gap. At the rim of an opening, and at the edge of the scan, the surface SHALL end within two details of a point.

#### Scenario: No overhanging rim
- **WHEN** a surface has an opening 20 details wide
- **THEN** no part of the mesh inside the opening is further than two details from a point

#### Scenario: The unseen back of a facade
- **WHEN** only the front of a wall was scanned
- **THEN** the mesh is the front alone, without a back or sides

### Requirement: Tiny loose pieces are removed
Meshing SHALL remove every piece whose bounding box has a diagonal below ten times the detail, and SHALL keep all others, however far from the rest. A piece is a set of triangles connected through shared corners.

#### Scenario: Around the limit
- **WHEN** pieces with a diagonal of 6 and of 14 details float above a floor
- **THEN** the mesh has the larger one and not the smaller one

#### Scenario: A distant piece
- **WHEN** two balls of 80 details stand 3,000 details apart
- **THEN** the mesh has both

#### Scenario: Pieces broken off by simplifying
- **WHEN** simplifying breaks a piece below the limit off a larger one
- **THEN** the finished mesh does not have it

### Requirement: The mesh is simplified to the wanted number of triangles
A surface with more triangles than wanted SHALL be simplified to about that number, never above it unless no further simplifying is possible. A surface with fewer SHALL stay as it is.

#### Scenario: More than wanted
- **WHEN** a ball gives 25,000 triangles and 1,000 are wanted
- **THEN** the mesh has between 950 and 1,000

#### Scenario: Fewer than wanted
- **WHEN** a surface gives 5,000 triangles and 1 million are wanted
- **THEN** the mesh has these 5,000

#### Scenario: Openings keep their shape
- **WHEN** a floor with holes of 9 and 20 details is simplified to a tenth of its triangles
- **THEN** the first is still closed and the second still open, and its rim has moved by less than two details

### Requirement: The surface faces outward
The front of the surface SHALL be the side that can be seen from outside, from above and from the sides, and neighbouring parts of one smooth surface SHALL agree. Where both sides can be seen equally well, the whole surface SHALL still face one way, and the run SHALL say that the outside is not clear.

#### Scenario: Houses on a ground
- **WHEN** the scan has a ground, houses with sloping roofs and a free-standing ball
- **THEN** the ground faces up, and walls, roofs and ball face away from their insides, also where they do not touch the ground

#### Scenario: A flat floor
- **WHEN** the scan is one level plane
- **THEN** the surface faces up

#### Scenario: A facade alone
- **WHEN** the scan is one upright plane
- **THEN** the whole surface faces the same side, and the run says that the outside is not clear

### Requirement: A coarse scan is measured by its own spacing
When the typical distance between neighbouring points is more than 1.5 times the detail, that distance SHALL take the detail's place in every rule of this specification, and the run SHALL say so.

#### Scenario: Coarse scan
- **WHEN** a wall is scanned with a point every 10 cm and the detail is 0.75 mm
- **THEN** the mesh covers the wall without holes, and the run names the 0.1 m that gaps and pieces are measured by

#### Scenario: Partly sparse scan
- **WHEN** most of a scan is as dense as the detail and some parts are sparse
- **THEN** the detail stays the measure

### Requirement: Size does not matter
Meshing SHALL treat scans that differ only in scale alike: every length it uses SHALL be a multiple of the detail.

#### Scenario: A chair and a city block
- **WHEN** the same shape is meshed at a thousandth and at a thousand times its size, with the detail scaled along
- **THEN** the same gaps are closed and the same pieces removed

### Requirement: Runs on the same scan agree
Two runs on the same working cloud with the same options SHALL close the same gaps and remove the same pieces, apart from ones within rounding of a limit. The meshes need not be the same byte for byte.

#### Scenario: Two runs
- **WHEN** a shape with gaps and pieces clearly on either side of the limits is meshed twice
- **THEN** both meshes have the same openings and pieces, their numbers of triangles differ by less than 1 %, and 99 % of each surface lies within a tenth of the detail of the other

### Requirement: The run says what meshing did
Meshing SHALL announce each long step as it starts, and SHALL print how much surface was added to close gaps and how much was scanned, how many pieces were removed, the limit for both in metres, and the number of triangles. Output of the libraries it uses SHALL NOT appear.

#### Scenario: Output of an ordinary run
- **WHEN** meshing succeeds
- **THEN** the user sees these numbers and no warning from a library

#### Scenario: Numbers the user can use
- **WHEN** a message names a detail
- **THEN** it is written so that `--detail` accepts it

### Requirement: Too much for the memory is refused early
Meshing SHALL compare the memory it will need with the memory that is free before its expensive steps. When it is not enough, it SHALL stop and name both amounts, a coarser `--detail` that would fit, and `--crop`.

#### Scenario: A very fine detail
- **WHEN** a detail leaves 100 million points and 13 GB are free
- **THEN** the run stops before the surface is built, with a `--detail` to use instead

#### Scenario: The sample scan
- **WHEN** meshing runs on the sample scan with the default detail
- **THEN** all its processes together stay under 10 GB

### Requirement: Points too far apart for the detail are refused
Meshing SHALL stop when the used part is longer than 16,000 times the detail, and SHALL name the finest `--detail` possible and `--crop`.

#### Scenario: A stray point
- **WHEN** one point lies 5 km from a church and the user passes `--detail 0.018`
- **THEN** the run stops and says that `--crop` can leave out points far away

### Requirement: A scan that gives no surface is explained
When no piece reaches the limit, meshing SHALL stop with a message that names the limit and what to change, and SHALL NOT write a mesh.

#### Scenario: A handful of points
- **WHEN** the working cloud has 1, 3 or 10 points
- **THEN** the run stops and says that no part of the scan is large enough for a surface

#### Scenario: Too few triangles wanted
- **WHEN** simplifying to the wanted number leaves no piece of the mesh
- **THEN** the run stops and suggests a larger `--triangles`

### Requirement: Meshing can be stopped at any moment
Ctrl-C SHALL end meshing within two seconds, whatever it is computing. When meshing ends, for whatever reason, none of its processes SHALL keep running.

#### Scenario: Ctrl-C during a long step
- **WHEN** the user presses Ctrl-C while the surface is being built
- **THEN** the command ends as for any Ctrl-C, without a traceback, and no process is left

#### Scenario: The command is killed
- **WHEN** the command itself is killed during meshing
- **THEN** the processes it started end by themselves within seconds

#### Scenario: Memory runs out all the same
- **WHEN** the system ends meshing because the memory ran out
- **THEN** the run stops with a message that says so and exits 1

#### Scenario: A library crashes
- **WHEN** a library ends the process that computes the surface
- **THEN** the run stops with exit 1 and a message that includes what the library printed
