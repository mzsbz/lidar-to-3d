# Design: ingest

The rules of the first stage: from the scan to the working cloud and the colour cloud. Settled with the user on 2026-12-22. How the code does it belongs to the change that builds it.

## What a user meets

1. **Detail follows the size of the scan.** The working cloud keeps one point per cube with an edge of 1/4000 of the longest side of the part that is used. The colour cloud's cubes are half as wide. The church, 73 m, gets 1.8 cm and 0.9 cm; a chair of 1 m gets 0.25 mm and 0.125 mm. `--detail METRES` sets the working cloud's edge instead, and the colour cloud stays at half of it. Where the scan is coarser than the cubes, every point is kept.
2. **Points in one cube become their average**, position and colour alike. That evens out the scanner's noise.
3. **The longest side is that of the points used:** after cropping, and without invalid points. The run prints the size, the detail it chose and the number of points before and after, so that a stray point far away, which makes the detail coarser, can be noticed. The answer to it is `--crop` or `--detail`.
4. **A scan without colours gives a plain grey model.** Ingest says so and writes no colour cloud. Texturing is skipped.
5. **A crop box without points stops the run.** The message shows the scan's own extent, so that the numbers can be corrected.
6. **The model keeps the scan's coordinates, unless the user asks otherwise.** With `--move-to-origin` it is left near zero instead, and a file next to it records by how much: `church.offset.json` for `church.glb`.
   Inside a run every scan is shifted, whatever the option says: by the middle of the used part in X and Y and by its lowest point in Z, each rounded to whole metres. The files between stages need this, because single precision cannot hold a survey's coordinates. **The vertices of the model stay near zero too, always.** What moves the model back to the scan's coordinates is a transform in the file, never changed vertices.
   - **GLB and FBX:** the transform is on the model's node. With `--move-to-origin` it is left out and the offset file is written.
   - **OBJ:** the format has no transforms. The model is near zero with or without the option, and the offset file is always written.
7. **Metres and Z up are assumed.** A PLY does not state either. There is no option for another unit or axis yet.
8. **A damaged scan stops the run.** That is a file with fewer points than its header lists, or a line or value that cannot be read. No model is made from part of a scan.
9. **Invalid points are skipped and counted.** A point is invalid when a coordinate is not a finite number. If none is left, the run stops.
10. **Progress is shown** while the scan is read, since that takes a minute or more on a large one.

## Input

- PLY in any of its three encodings, with the points as its first element. Further elements, such as faces, are ignored.
- Positions `x y z` in any number type. They are handled in double precision until the shift is taken off.
- Colours `red green blue`, as 8-bit or 16-bit whole numbers, the latter scaled to 8 bits. Colours of another type, or only some of the three, are refused before the run with a message, not treated as missing.
- All other properties are ignored, normals included.

## Memory

The scan is never held whole. Memory follows the number of points kept, not the size of the file. On the sample scan the stage must stay under 6 GB on a machine with 16 threads.

## The offset file

Belongs to the model and is written by export whenever the model file itself does not carry the shift: for a GLB or FBX with `--move-to-origin`, and for every OBJ. It is placed, refused when it already exists, and removed on failure like the model's other files. When none will be written, its name is not checked.

It holds the shift as three numbers in metres, in the scan's axes with Z up, and a sentence that says how to use them. The model has Y up, so the sentence gives the sum for each axis; see the entry of 2026-12-23, from export.

## Played through

| Scan | Result |
| --- | --- |
| The church: 177 million points, 73 m, within 50 m of zero | 1.8 cm and 0.9 cm, model at the scan's coordinates |
| The church with `--move-to-origin` | model near zero, offset file written |
| The church, cropped to one tower of 8 m | 2 mm and 1 mm, close to the scan's own spacing |
| A chair, 1 m, spacing 1 mm | every point kept |
| A survey at 500 km east, 4100 km north, 800 m up | the model stands at those coordinates, with the same detail as a scan near zero |
| Points with intensity only | grey model |
| One point at 5 km by mistake | 1.25 m detail; the printed size and detail show that something is wrong |
| A crop box in the wrong coordinates | stops, shows the extent |
| A file cut off during copying | stops, says how many points are missing |

## Left to other sittings

- **Meshing:** what it needs in memory for a very fine `--detail`, floating fragments, normals.
- **Export:** which grey, how the offset file and the transform relate to swapped axes. Some viewers may still shake or show nothing at such distances; `--move-to-origin` is the answer to that.
- **Later:** other units and axes, for scans from phones.

## Entries

- **2026-12-22.** The first version shifted only coordinates beyond 1000 m, left the model shifted and always wrote the offset file then. The user decided that the model goes back to the scan's coordinates by default, with an option to move it to the origin.
- **2026-12-22, later.** The user decided that vertices are always near zero and that only a transform moves the model back. An OBJ has none, so it stays near zero and always gets the offset file.
- **2026-12-22, FBX.** The user asked for FBX as a third format, chosen by the extension `.fbx`. It is one file with the image inside, and carries the shift like a GLB.
- **2026-12-22, built.** Building ingest added two refusals that the rules above did not name:
  - A `--detail` below a millionth of the longest side. Below that, positions in single precision are too coarse for the cubes, which would be filled with rounding errors. The message names the finest detail the scan allows.
  - A list among the properties of a point. It makes points different in size, so a binary file could not be read in pieces.

  The limit of 6 GB holds: on the sample scan all processes together used 2.3 GB at the peak.
- **2026-12-23, from meshing.** A stray point more than 16,000 times the measure away stops the run in meshing. The measure is the detail or, on a coarser scan, the distance between the points. `--detail` alone is then no answer: one coarse enough to be accepted is too coarse for the rest of the scan. Only `--crop` helps.
- **2026-12-23, points without a colour.** The user decided that a point that is exactly 0, 0, 0 in the scan has no colour. It counts for the shape, but not for the colour cloud, so its place takes the colour of the nearest point that has one. When every point used is black, the scan counts as one without colours. A real street showed the need: 4.7 % of its points are black because no camera saw them, and none has a brightest channel from 1 to 9. The run mentions such points from one in a thousand on. Accepted: a place that really is pure black takes its neighbour's colour.
- **2026-12-23, from export.**
  - **The shift is rounded to a whole number that single precision holds.** Up to 16,777,216 m that is every whole metre, so nothing changes. Above, as with a zone number in front of the coordinates, it is every second or fourth. Blender keeps transforms in single precision, and turned a shift of 32,500,041 m into 32,500,040, so the model stood a metre off.
  - **The model has Y up, so the offset file spells out the sums:** scan x = model x + 500040, scan y = 4100030 - model z, scan z = model y + 812. For a program that turns the model so that Z is up, such as Blender, it adds: scan position = shown position + offset.
  - **Some programs do show a model far from zero jagged or not at all.** The run says so right after ingest, and names `--move-to-origin`. Which ones, and from where on, is in [design-export.md](design-export.md).
