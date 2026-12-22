"""The `lidar-to-3d` command: options, messages and exit codes."""

import argparse
import sys
from pathlib import Path

from lidar_to_3d import InputError, LidarTo3dError, pipeline
from lidar_to_3d.export import ModelFormat
from lidar_to_3d.ingest import CropBox


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    options = parser.parse_args(argv)
    try:
        crop = CropBox(tuple(options.crop[:3]), tuple(options.crop[3:])) if options.crop else None
        pipeline.run(options.scan, options.output, crop=crop, keep_work=options.keep_work)
    except InputError as error:
        parser.error(str(error))
    except LidarTo3dError as error:
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted, so no model was written.", file=sys.stderr)
        return 130
    print(f"The model is ready: {options.output}")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lidar-to-3d", description="Turn a LiDAR scan into a textured 3D model."
    )
    parser.add_argument("scan", metavar="scan.ply", type=Path, help="the scan, a PLY point cloud")
    extensions = " or ".join(f".{member}" for member in ModelFormat)
    parser.add_argument(
        "-o",
        "--output",
        metavar="MODEL",
        type=Path,
        required=True,
        help=f"the model to write, ending in {extensions}; an existing file is not overwritten",
    )
    parser.add_argument(
        "--crop",
        nargs=6,
        type=float,
        metavar=("XMIN", "YMIN", "ZMIN", "XMAX", "YMAX", "ZMAX"),
        help="use only the part of the scan inside this box, in the scan's own coordinates",
    )
    parser.add_argument(
        "--keep-work",
        action="store_true",
        help="keep the folder with the intermediate files, next to the model",
    )
    return parser
