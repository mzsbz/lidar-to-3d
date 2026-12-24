# Spec Delta

## MODIFIED Requirements

### Requirement: The surface faces outward
The front of the surface SHALL be the side that can be seen from outside: from above and the sides, and where that does not decide it, from below. Undersides of objects SHALL face down, the two sides of a thin object SHALL face away from each other, and neighbouring parts of one smooth surface SHALL agree. Ground hidden by something above it, such as trees, plants or a wide low roof, MAY face down in part. An edge that runs out to a knife's edge, and a level plate thinner than 8 measures, MAY face inward in part. Where both sides can be seen equally well, the whole surface SHALL still face one way, and the run SHALL say that the outside is not clear.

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
