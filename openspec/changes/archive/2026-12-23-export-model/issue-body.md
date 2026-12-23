Tracking issue for change `export-model`, part of the `scan-to-model` arc.

## Summary

The program turns a scan into a surface with the scan's colours, but stops before it writes a file that the user can open. This change writes the finished model as GLB, FBX or OBJ. After it, the command works from start to end.

## Problem

- Every run ends with the message that the last step does not exist yet.
- The file that says where a model near zero belongs tells the user to read the model "with Z up", but the models have Y up.
- Models that stand at survey coordinates, some hundred kilometres from zero, look broken in some programs. In the trial Blender and Babylon.js showed a jagged roof, and a small figurine beyond recognition or not at all.

## Proposal

- The model has every triangle of the surface, the colours as one JPEG, and Y up. The viewer lights it as it does by default. A GLB asks for both sides to be visible. A scan without colours gives a grey model.
- Smooth normals in every format, so that viewers do not show single triangles.
- GLB and FBX stand at the scan's coordinates. With `--move-to-origin`, and always for OBJ, the model stays near zero, and a file next to it gives the sums that lead back to the scan.
- When a scan lies so far from zero that some programs cannot show it, the run says so early and names `--move-to-origin`.
- GLB and OBJ are written by the program itself, and Blender writes FBX. The map of the arc gave all formats to Blender. The user agreed to the change. Blender leaves out some triangles, and GLB and OBJ then work without it.
- Every kind of GLB is checked with the official Khronos validator in the automatic tests, in CI too. OBJ and FBX have no official open validator, so independent readers check them.
- An FBX without Blender is refused before the work starts. A full disk is explained in one sentence.

## Consequences

- On the sample church, trial scripts needed 4 to 7 seconds and less than 1 GB for a format. The files have 66 MB (GLB), 65 MB (FBX) and 155 MB (OBJ with its image).
- GLB and OBJ need no Blender and can be tested completely in CI. FBX is tested only on machines with Blender.
- The image of an OBJ is `church.jpg`. The plan so far said `church.png`.
- The trial's files opened in three.js, F3D and Blender, and the GLB in Babylon.js. The light of the viewer comes on top of the shadows in the scan's colours. Programs such as Unity, Unreal or Windows' viewer could not be tried.
