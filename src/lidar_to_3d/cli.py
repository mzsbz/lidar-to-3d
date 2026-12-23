"""The `lidar-to-3d` command: options, messages and exit codes."""

import argparse
import sys
from pathlib import Path

from lidar_to_3d import InputError, LidarTo3dError, interrupts, meshing, pipeline, texturing
from lidar_to_3d.export import ModelFormat
from lidar_to_3d.ingest import CropBox


def command() -> int:
    """What is installed as `lidar-to-3d`: :func:`main` for a process that ends after it."""
    with interrupts.once():
        try:
            return _run(None)
        finally:
            interrupts.ignore_until_exit()


def main(argv: list[str] | None = None) -> int:
    """Run the command and return its exit code. Ctrl-C works as before once it returns."""
    with interrupts.once():
        return _run(argv)


def _run(argv: list[str] | None) -> int:
    try:
        try:
            return _run_to_the_end(argv)
        finally:
            interrupts.disarm()
    except KeyboardInterrupt:
        print("Interrupted, so no model was written.", file=sys.stderr)
        return 130


def _run_to_the_end(argv: list[str] | None) -> int:
    parser = _parser()
    options = parser.parse_args(argv)
    try:
        crop = CropBox(tuple(options.crop[:3]), tuple(options.crop[3:])) if options.crop else None
        pipeline.run(
            options.scan,
            options.output,
            crop=crop,
            detail=options.detail,
            triangles=options.triangles,
            texture_size=options.texture_size,
            move_to_origin=options.move_to_origin,
            keep_work=options.keep_work,
        )
    except InputError as error:
        parser.error(str(error))
    except LidarTo3dError as error:
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return 1
    print(f"The model is ready: {options.output}")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lidar-to-3d", description="Turn a LiDAR scan into a 3D model."
    )
    parser.add_argument("scan", metavar="scan.ply", type=Path, help="the scan, a PLY point cloud")
    parser.add_argument(
        "-o",
        "--output",
        metavar="MODEL",
        type=Path,
        required=True,
        help=f"the model to write, ending in {ModelFormat.extensions()}; "
        "an existing file is not overwritten",
    )
    parser.add_argument(
        "--crop",
        nargs=6,
        type=float,
        metavar=("XMIN", "YMIN", "ZMIN", "XMAX", "YMAX", "ZMAX"),
        help="use only the part of the scan inside this box, in the scan's own coordinates",
    )
    parser.add_argument(
        "--detail",
        type=float,
        metavar="METRES",
        help="how fine the shape is: points in a cube of this width become one, and for the "
        "colours in one half as wide; by default 1/4000 of the longest side of the part used",
    )
    parser.add_argument(
        "--triangles",
        type=int,
        default=meshing.DEFAULT_TRIANGLES,
        metavar="COUNT",
        help=f"about how many triangles the mesh has, at least {meshing.LEAST_TRIANGLES}; "
        "by default %(default)s. A surface with fewer stays as it is",
    )
    parser.add_argument(
        "--texture-size",
        type=int,
        default=texturing.DEFAULT_SIZE,
        metavar="PIXELS",
        help=f"the width and height of the colour image, from {texturing.SMALLEST_SIZE} to "
        f"{texturing.LARGEST_SIZE}; by default %(default)s. More pixels show more only where "
        "the scan has points for them",
    )
    parser.add_argument(
        "--move-to-origin",
        action="store_true",
        help="leave the model near zero instead of at the scan's coordinates. A GLB or FBX then "
        "gets a file next to it that holds the offset, such as church.offset.json. An OBJ always "
        "stays near zero and always gets that file. Some programs cannot show a model far from "
        "zero properly",
    )
    parser.add_argument(
        "--keep-work",
        action="store_true",
        help="keep the folder with the intermediate files, next to the model",
    )
    return parser
