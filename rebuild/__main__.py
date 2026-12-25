"""The command `python -m rebuild`: options, messages and exit codes."""

import argparse
import sys
from pathlib import Path

from lidar_to_3d import InputError, LidarTo3dError, interrupts
from rebuild.building import CHURCH, Building


def _frame(options: argparse.Namespace) -> int:
    from rebuild import frame

    building = Building.read(options.building)
    measured = frame.measure(building, options.scan, options.model)
    x, y, z = measured.origin
    print(f"Measured: the front faces {measured.front:.4f} degrees, the origin is {x}, {y}, {z}.")
    if building.recorded is None:
        print("No frame is recorded yet.")
    else:
        print(f"Difference from the record: {frame.difference(building.recorded, measured)}.")
    if options.write:
        building.write_frame(measured)
        print(f"Recorded in {building.file}.")
    else:
        print("Nothing was changed. --write records what was measured.")
    return 0


def _add_files(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--scan", type=Path, required=True, help="the scan, a PLY point cloud")
    parser.add_argument(
        "--model", type=Path, required=True, help="the scan's model from lidar-to-3d, a GLB"
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m rebuild",
        description="Rebuild a scanned building in Blender. rebuild/README.md says how.",
    )
    commands = parser.add_subparsers(metavar="COMMAND")

    def add(name: str, function, text: str) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(function=function)
        command.add_argument(
            "--building",
            type=Path,
            default=CHURCH,
            metavar="FOLDER",
            help="the building's folder, by default the church's",
        )
        return command

    command = add("frame", _frame, "measure the building's frame and compare it with the record")
    _add_files(command)
    command.add_argument("--write", action="store_true", help="record what was measured")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run a command and return its exit code."""
    parser = _parser()
    options = parser.parse_args(argv)
    if not hasattr(options, "function"):
        parser.print_help()
        return 0
    try:
        with interrupts.once():
            return options.function(options)
    except InputError as error:
        parser.error(str(error))
    except LidarTo3dError as error:
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
