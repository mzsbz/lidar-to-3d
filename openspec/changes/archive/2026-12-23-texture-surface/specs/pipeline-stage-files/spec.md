# Spec Delta

## MODIFIED Requirements

### Requirement: Textured mesh
The textured mesh SHALL be an OBJ file with Z up, the triangles of the mesh in the same order, a UV from 0 to 1 for every corner of every triangle and one material, together with its MTL file and one PNG colour image. The image SHALL be square and have 8-bit red, green and blue without transparency. The files SHALL refer to each other by relative path.

#### Scenario: Blender reads it
- **WHEN** Blender imports a textured mesh with Z up
- **THEN** its positions are unchanged, every corner has its UV, and the image loads

#### Scenario: The image is missing
- **WHEN** a stage leaves a textured mesh without its image
- **THEN** the run fails and names the missing file

### Requirement: Invalid content is not handed over
Writing a cloud or a mesh SHALL fail when it would be empty or its arrays do not fit together. Writing a cloud SHALL also fail when a stored position would not be a finite number. Reading a cloud SHALL fail when any of its points cannot be read, and reading a mesh when any of its vertices or triangles cannot be read. An empty result SHALL never be passed on as if it were valid.

#### Scenario: Empty cloud
- **WHEN** a stage tries to write a cloud without points
- **THEN** it fails and no file is written

#### Scenario: A position too large to store
- **WHEN** a stage tries to write a cloud with a position beyond single precision, such as 1e300
- **THEN** it fails and no file is written

#### Scenario: Damaged cloud
- **WHEN** a stage reads a cloud file that is not a valid PLY
- **THEN** it fails and names the file, instead of continuing with zero points

#### Scenario: Cloud cut short
- **WHEN** a stage reads a cloud file that ends before its last point
- **THEN** it fails and names the file, instead of continuing with arbitrary values in place of the missing points

#### Scenario: Damaged mesh
- **WHEN** a stage reads a mesh file that is not a valid PLY, ends before its last triangle, or has a triangle that names a vertex that does not exist
- **THEN** it fails and names the file
