# Changelog

## 0.1.0 (2026-12-24)

The first version. lidar-to-3d turns a LiDAR scan, a PLY point cloud, into a textured 3D model with one command.

### What it does

- **Reads very large scans.** The largest one tried has 177 million points.
- **Builds one surface** of about 1 million triangles. It closes small gaps, leaves larger unseen areas open and removes small loose pieces.
- **Puts the scan's colours on the model** as an image, 8192 x 8192 pixels by default. A scan without colours gives a plain grey model.
- **Writes GLB, FBX or OBJ.** GLB is the one to start with.
- **Keeps the scan's coordinates** in GLB and FBX. `--move-to-origin` leaves the model near zero instead, for programs that cannot show one far away. An OBJ is always near zero.

It was tried on a church, a street, a small figurine and stone tools. The figurine takes about half a minute. The church, with 177 million points, takes about 7 minutes and 8 GB of memory on a computer with 16 processor threads.

### What you need

Linux on x86-64 and [Nix](https://nixos.org/download/). The [README](https://github.com/mzsbz/lidar-to-3d#running-it) says how to run it. The scan has to be in metres, with Z pointing up.

### Known problems

- **Holes in some programs.** FBX and OBJ cannot ask for both sides of a surface to be shown. Where a part faces the wrong way, some programs show a hole. This can happen on knife-sharp edges and very thin plates ([#29](https://github.com/mzsbz/lidar-to-3d/issues/29)), and on ground hidden under trees, plants or wide low roofs. A GLB shows both sides.
- **Scans made indoors** may face the wrong way round.
- **Thin things** such as wires and crosses break into pieces, and parts with far fewer points than the rest can get holes or vanish.
- **Memory:** a street scan of 108 million points needed 6 GB just to be read ([#18](https://github.com/mzsbz/lidar-to-3d/issues/18)).
- **An OBJ of the church shows stripes on the roof** in the viewer F3D ([#22](https://github.com/mzsbz/lidar-to-3d/issues/22)). GLB and FBX do not.
- **The size of very small objects** is printed too roughly, as 0.01 m. The model itself is right ([#15](https://github.com/mzsbz/lidar-to-3d/issues/15)).
- **Not tried:** Unity, Unreal, Maya, 3ds Max, SketchUp, and the viewers that come with Windows, macOS and telephones.
