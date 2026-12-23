Tracking issue for change `export-model`, part of the `scan-to-model` arc.

## Summary

The program turns a scan into a surface with the scan's colours, but stops before it writes a file that the user can open. This change writes the finished model as GLB, FBX or OBJ. After it, the command works from start to end.

## Problem

- Every run ends with the message that the last step does not exist yet.
- The file that says where a model near zero belongs tells the user to read the model "with Z up", but the models have Y up.
- Models that stand at survey coordinates, some hundred kilometres from zero, look broken in some programs. In the trial Blender and Babylon.js showed a jagged roof, and a small figurine not at all.

## Proposal

- The model has every triangle of the surface, the colours as one JPEG, and Y up. A GLB asks viewers to add no light and to show both sides. A scan without colours gives a grey model.
- GLB and FBX stand at the scan's coordinates. With `--move-to-origin`, and always for OBJ, the model stays near zero, and a file next to it gives the sums that lead back to the scan.
- When a scan lies so far from zero that some programs cannot show it, the run says so early and names `--move-to-origin`.
- GLB and OBJ are written by the program itself, and Blender writes FBX. **This waits for the user's decision**, because the map of the arc gives all formats to Blender.
- An FBX without Blender is refused before the work starts. A full disk is explained in one sentence.

## Consequences

- On the sample church, trial scripts needed 3 to 6 seconds and less than 1 GB for a format. The files have 56 MB (GLB), 65 MB (FBX) and 117 MB (OBJ with its image).
- GLB and OBJ need no Blender and can be tested completely in CI. FBX is tested only on machines with Blender.
- The image of an OBJ is `church.jpg`. The plan so far said `church.png`.
- The trial's files opened in three.js, F3D and Blender, and the GLB in Babylon.js. F3D 4.0.1 shows a GLB with colours white, whoever wrote it. Programs such as Unity, Unreal or Windows' viewer could not be tried.
