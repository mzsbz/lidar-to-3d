# pipeline-meshing Specification

## Purpose

Defines how the working cloud becomes the mesh: which gaps are closed, what is left open or removed, how many triangles remain, which side faces outward, what the user learns on the way, and what stops the stage.

## Requirements

### Requirement: One measure for every length
Every length meshing uses SHALL be a multiple of one measure for the whole scan: the larger of the detail and the typical distance between neighbouring points of the working cloud. When that distance is clearly larger than the detail, the run SHALL say that it decided, and no message SHALL suggest a finer `--detail`.

#### Scenario: Dense scan
- **WHEN** the points before thinning are much closer together than the detail
- **THEN** the measure is the detail, or at most 3 % more, and the run does not mention the distance between the points

#### Scenario: Coarse scan
- **WHEN** a wall is scanned with a point every 10 cm and the detail is 0.75 mm
- **THEN** the mesh covers the wall without holes, and the run says that gaps and pieces are measured by the distance between the points

#### Scenario: No jump
- **WHEN** scans of the same shape differ only in how far apart their points are, from closer than the detail to three times as far
- **THEN** each closes holes of 9 measures and leaves holes of 12 open

#### Scenario: Partly sparse scan
- **WHEN** most of a scan is as dense as the detail and a smaller part is sparser
- **THEN** the sparse part is measured like the rest and can have holes

### Requirement: Small gaps are closed
Meshing SHALL close a gap in the scanned surface when no part of the surface that fills it is further from a point than five times the measure, which is half the limit of ten times the measure.

#### Scenario: A hole below the limit
- **WHEN** a flat, evenly scanned surface has a round hole 9 measures wide
- **THEN** the mesh covers the hole completely

#### Scenario: A hole above the limit
- **WHEN** the hole is 12 measures wide
- **THEN** the mesh leaves it open

#### Scenario: The limit follows the detail
- **WHEN** a scan is as dense as its default detail and the user passes a `--detail` twice as coarse
- **THEN** gaps twice as wide are closed

### Requirement: Larger openings stay open
Meshing SHALL remove surface that no point supports and that does not close a small gap. At the rim of an opening, and at the edge of the scan, the surface SHALL end within two measures of a point.

#### Scenario: No overhanging rim
- **WHEN** a surface has an opening 20 measures wide
- **THEN** no part of the mesh inside the opening is further than two measures from a point

#### Scenario: The unseen back of a facade
- **WHEN** only the front of a wall was scanned
- **THEN** the mesh is the front alone, without a back or sides

### Requirement: Tiny loose pieces are removed
Meshing SHALL remove every piece whose bounding box has a diagonal below ten times the measure, and SHALL keep all others, however far from the rest. A piece is a set of triangles connected through shared corners. Simplifying to far fewer triangles than the default can shrink larger pieces below the limit, and these SHALL be removed as well.

#### Scenario: Around the limit
- **WHEN** pieces with a diagonal of 6 and of 14 measures float above a floor
- **THEN** the mesh has the larger one and not the smaller one

#### Scenario: A distant piece
- **WHEN** two balls of 80 measures stand 3,000 measures apart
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
- **WHEN** a floor with holes of 9 and 20 measures is simplified to a tenth of its triangles
- **THEN** the first is still closed and the second still open, and its rim has moved by less than two measures

### Requirement: The surface faces outward
The front SHALL be the side seen from outside: from above and the sides or, if that does not decide, from below. Undersides SHALL face down, a thin object's two sides away from each other, and parts of one smooth surface alike. Ground hidden by plants, a wide low roof or the like MAY face down in part; a knife-sharp edge or level plate thinner than 8 measures MAY face inward in part. If both sides are seen equally well, all SHALL face one way, and the run SHALL say the outside is not clear.

#### Scenario: Houses on a ground
- **WHEN** the scan has a ground, houses with sloping roofs and a free-standing ball
- **THEN** the ground faces up, and walls, roofs and ball face away from their insides, also where they do not touch the ground

#### Scenario: A flat floor
- **WHEN** the scan is one level plane
- **THEN** the surface faces up

#### Scenario: A facade alone
- **WHEN** the scan is one upright plane
- **THEN** the whole surface faces the same side, and the run says that the outside is not clear

#### Scenario: A figurine on a hollow base
- **WHEN** a scanned object stands on a round base 300 measures wide, whose underside is slightly hollow
- **THEN** at least 99.5 % of what is seen of the mesh from below shows its front

#### Scenario: A large box
- **WHEN** a closed box of 300 x 300 x 30 measures, or a cube of 150, is level or tilted by up to 20 degrees
- **THEN** at least 95 % of its underside faces down

#### Scenario: A small flat box
- **WHEN** a closed level box of 60 x 60 x 10 or 120 x 120 x 15 measures has its sides along the axes of the scan
- **THEN** at least 98 % of its underside faces down, and at least 99.5 % of what is seen of its mesh from above and from below shows its front

#### Scenario: An object with a thin edge
- **WHEN** a closed object 120 measures wide and 27 thick gets thinner towards its rim, where it is 3 measures thick
- **THEN** at least 99.5 % of what is seen of its mesh from above and from below shows its front

#### Scenario: A thin plate
- **WHEN** a closed level plate of 100 x 100 measures is 8 measures thick, or 5 measures thick with its sides at an angle to the axes of the scan
- **THEN** at least 98 % of its underside faces down

#### Scenario: A thin upright wall
- **WHEN** a wall 5 measures thick, scanned from both sides, stands on a ground
- **THEN** at least 99 % of its two sides faces away from the inside of the wall

#### Scenario: Ground under a roof
- **WHEN** a roof 200 measures wide lies 20 measures above a larger ground
- **THEN** the roof and all of the ground face up

#### Scenario: Ground under a very wide low roof
- **WHEN** a roof 300 measures wide lies 20 measures above a larger ground
- **THEN** the roof and the open ground face up, and at least 80 % of the covered ground does

### Requirement: Size does not matter
Meshing SHALL treat scans that differ only in scale alike.

#### Scenario: A chair and a city block
- **WHEN** the same shape is meshed at a thousandth and at a thousand times its size, with the detail scaled along
- **THEN** the same gaps are closed and the same pieces removed

### Requirement: Runs on the same scan agree
Two runs on the same working cloud with the same options SHALL close the same gaps and remove the same pieces, apart from ones within rounding of a limit. The meshes need not be the same byte for byte.

#### Scenario: Two runs
- **WHEN** a shape with gaps and pieces clearly on either side of the limits is meshed twice
- **THEN** both meshes have the same openings and pieces, their numbers of triangles differ by less than 1 %, and 99 % of each surface lies within a tenth of the measure of the other

### Requirement: The run says what meshing did
Meshing SHALL announce each long step as it starts, and SHALL print how much surface was added to close gaps and how much was scanned, how many pieces were removed, the limit for both in metres, and the number of triangles. Output of the libraries it uses SHALL NOT appear.

#### Scenario: Output of an ordinary run
- **WHEN** meshing succeeds
- **THEN** the user sees these numbers and no warning from a library

#### Scenario: Numbers the user can use
- **WHEN** a message names a detail
- **THEN** it is written so that `--detail` accepts it

### Requirement: Too much for the memory is refused early
Meshing SHALL compare the memory it will need with the memory that is free before its expensive steps. When it is not enough, it SHALL stop and name both amounts, a coarser `--detail` that would fit if there is one, and `--crop`.

#### Scenario: A very fine detail
- **WHEN** a detail leaves 100 million points and 13 GB are free
- **THEN** the run stops before the surface is built, with a `--detail` to use instead

#### Scenario: The distance between the points decides
- **WHEN** the memory is not enough and the points are several times further apart than the detail
- **THEN** the `--detail` named is coarser than that distance, and a run with it fits

#### Scenario: No detail fits
- **WHEN** so little memory is free that no `--detail` would leave a surface that fits
- **THEN** the message suggests closing other programs and `--crop`, and names no `--detail`

#### Scenario: The sample scan
- **WHEN** meshing runs on the sample scan with the default detail
- **THEN** all its processes together stay under 10 GB

### Requirement: Scans too long for the measure are refused
Meshing SHALL stop when the used part is longer than 16,000 times the measure, and SHALL name the finest `--detail` possible and `--crop`.

#### Scenario: A stray point
- **WHEN** one point lies 5 km from a church and the user passes `--detail 0.018`
- **THEN** the run stops and says that `--crop` can leave out points far away

### Requirement: A scan that gives no surface is explained
When no piece reaches the limit, meshing SHALL stop with a message that says what to change, and SHALL NOT write a mesh. The message SHALL name the limit, unless the wanted number of triangles is the cause.

#### Scenario: A handful of points
- **WHEN** the working cloud has 1, 3 or 10 points
- **THEN** the run stops and says that no part of the scan is large enough for a surface

#### Scenario: Points too far apart
- **WHEN** a scan 50 cm long has a point every 10 cm and the detail is 0.125 mm
- **THEN** the run stops, says how far apart the points are, and does not suggest a finer `--detail`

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
