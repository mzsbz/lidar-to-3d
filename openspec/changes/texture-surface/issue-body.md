Tracking issue for change `texture-surface`, part of the `scan-to-model` arc.

## Summary

The program turns a scan into a surface, but the surface has no colours yet. This change puts the scan's colours on it as an image of 8192 x 8192 pixels, or of another size the user chooses. Roof tiles and the clock face of the sample church become visible, with about one centimetre per pixel. After it, only writing the finished model file is missing.

## Problem

- A run on a scan with colours stops after the surface is built and says that the next stage does not exist.
- Two things went wrong on the way to a plan, and would hit users: unwrapping a generated model of a few millimetres gave nothing at all, and a generated street of 1000 by 10 m used 2.5 % of the image.
- When the command is killed while Blender works, Blender runs on.

## Proposal

- `texturing.run` builds the textured mesh from the mesh and the colour cloud: an OBJ with UVs, its MTL and `colour.png`. Every pixel gets the colour of the nearest scanned point.
- xatlas unwraps the mesh in blocks, in a process with a time limit. If it hangs or fails, Blender unwraps and the run says that the texture is less sharp.
- Open3D finds which place each pixel covers, by casting rays at the triangles laid flat. Blender was meant to do it, but took longer and needed more memory. No GPU is needed.
- `--texture-size PIXELS` sets the size of the image, from 512 to 16384.
- Blender ends together with the command, and a call to it can have a time limit.
- The findings are recorded in `docs/arcs/open/scan-to-model/design-texturing.md`.

## Consequences

- On the church the trial took a little over a minute and 3.9 GB of memory. At 16384 pixels it took about 2.5 minutes and 6.3 GB.
- `xatlas` becomes a dependency. Its licence is MIT.
- Blender is needed for this stage only when xatlas fails.
- With `--keep-work` the textured mesh can be opened in a viewer. The command itself still writes no model until export is built.
- The finished model's JPEG is not part of this change. Export writes it.
