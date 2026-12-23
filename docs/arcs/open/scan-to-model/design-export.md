# Design: export

The rules of the last stage: from the textured mesh, or the mesh of a scan without colours, to the model the user gets. Settled with the user on 2026-12-23. How the code does it belongs to the change that builds it.

## What a user meets

1. **No added light on the scan's colours.** The colours already contain the sunlight and shadows of the day of the scan. With a viewer's light on top, shadows would appear twice and dark places would get darker. GLB can ask viewers for this, though a viewer may ignore it. FBX and OBJ have no standard way to ask, so programs will probably light those. The price is less relief: shape shows only through the colours.
2. **The grey model gets light.** Without it, only its outline would be seen. It is a plain, neutral light grey.
3. **Surfaces are visible from both sides.** A scan often sees only one side of a wall, and many viewers hide the back, so the wall would disappear when seen from behind. GLB can ask for it. With FBX and OBJ it depends on the program.
4. **OBJ has Y up.** The format cannot say which way is up, so every program guesses. Y up is what Blender expects by default. Z up would match the scan and suit surveying programs, but the model would lie on its side wherever Y up is expected. The user wants a model that opens easily in viewers.
5. **The colour image is a JPEG of quality 90** in every format. Trial on the church at 8192 px: 26 MB, where the PNG has 77 MB. GLB and FBX hold it inside, OBJ has it as a file next to it.
6. **The vertices stay near zero.** In GLB and FBX a transform moves the model back to the scan's coordinates. `--move-to-origin` leaves it out and writes the offset file. OBJ has no transforms and always gets the offset file. The rules are in [design-ingest.md](design-ingest.md).
7. **The offset file must be right for a model with Y up.** It holds the shift in the scan's axes, with Z up. Its sentence has to let a user who sees Y up get back to the scan's coordinates without guessing.

## Ruled out

- **Light on every model:** more relief, but the shadows of the scan would count twice.
- **Z up in OBJ, or an option for it:** see rule 4. An option can come when someone needs it.
- **PNG in the finished model:** three times as large on the church.

## Not known yet

Decided above, but not tried. The change has to find out and write the answers here:

- How the files look in at least one program besides Blender. So far nothing else has opened any of them.
- Whether a model far from zero, such as 500 km east and 4100 km north, shakes or stays invisible there. `--move-to-origin` is the answer if so, and the user should then be told.
- Whether that program respects "no added light" and "both sides" in GLB, and what it does with FBX and OBJ.
- Time and memory of export for the church in each format.

Known from texturing: Open3D's image writer can report success on a full disk when the image is small, so the written JPEG has to be checked too.
