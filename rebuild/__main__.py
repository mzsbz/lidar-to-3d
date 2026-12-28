"""The command `python -m rebuild`: options, messages and exit codes."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

import numpy as np

from lidar_to_3d import InputError, LidarTo3dError, explained, interrupts
from rebuild import assembly, outlines
from rebuild.box import Box
from rebuild.building import CHURCH, Building
from rebuild.parts import PartsList, Region, Seen, read_reasons
from rebuild.views import Axis, Section, Side, View
from rebuild.volumes import Volumes

if TYPE_CHECKING:
    from PIL import Image

    from rebuild.ground import Corner, Ground

_LONGER_SIDE = 1600  # pixels
_BEYOND = 1.0  # metres outside of an edge that `heights` measures as well
_WIDE = 1.0  # metres: a place of the parts list that is narrower is no surface with heights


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


def _blueprint(options: argparse.Namespace) -> int:
    from rebuild import blueprint

    building = Building.read(options.building)
    made = blueprint.make(building, options.scan, options.model, _out(options))
    print(f"The blueprint is ready: {made.folder}")
    return 0


def _view(options: argparse.Namespace) -> int:
    from rebuild import blueprint, drawings
    from rebuild.drawings import Light, Shot

    is_scan = options.of == "scan"
    if options.points and not is_scan:
        raise InputError("only the scan has points. Leave out --points, or --of rebuild")
    if options.points and options.grey:
        raise InputError("points have no light of their own. Leave out --points or --grey")
    building, out = Building.read(options.building), _out(options)
    box = Box.of(options.box)
    view = View("view", Side(options.side), box, options.scale or _fitting(options.side, box))
    width, height = view.size
    if options.points:
        made = blueprint.read(building, out)
        target = options.to or _drawing(out, f"points-{options.side}", box)
        count = drawings.draw_points(view, made.points, target)
        size = f"{width} x {height} pixels, {view.scale:g} for each metre"
        print(f"{target}: {size}, {count:,} points. Magenta: no point")
        return 0
    file = blueprint.read(building, out).scan_file if is_scan else out / assembly.FILE
    if not file.is_file():
        raise LidarTo3dError(f"{file} does not exist. Make it with: {assembly.BUILD_IT}")
    light = Light.GREY if options.grey else Light.NONE if is_scan else Light.SOFT
    kind = "-grey" if options.grey else ""
    target = options.to or _drawing(out, f"{options.of}-{options.side}{kind}", box)
    drawings.render(file, [Shot(view, light, target)])
    print(f"{target}: {width} x {height} pixels, {view.scale:g} for each metre")
    return 0


def _section(options: argparse.Namespace) -> int:
    from rebuild import blueprint, drawings

    building, out = Building.read(options.building), _out(options)
    box, axis = Box.of(options.box), Axis(options.axis)
    scale = options.scale or _fitting(axis.side, box)
    section = Section("section", axis, options.at, box, scale)
    made = blueprint.read(building, out) if options.of != "rebuild" else None
    rebuild = assembly.Church.read(out).surface if options.of != "scan" else None
    target = options.to or _drawing(out, f"{options.of}-{axis}-{options.at:g}", box)
    drawings.draw_section(section, target, made and made.surface, made and made.points, rebuild)
    width, height = section.view.size
    print(f"{target}: {width} x {height} pixels, {scale:g} for each metre")
    return 0


def _heights(options: argparse.Namespace) -> int:
    from rebuild import blueprint
    from rebuild.ground import Ground

    building, out = Building.read(options.building), _out(options)
    parts, volumes = PartsList.read(building.parts), Volumes.read(building.volumes)
    if not options.spacing > 0:
        raise InputError("--spacing has to be above zero")
    bodies: list[Box] = []
    for number in options.without or ():
        entry = parts.find(number)
        if entry is None:
            raise InputError(f"the parts list has no entry {number}, which --without names")
        bodies += entry.places
    edge, zones = _edge(options, volumes), volumes.zones[Region.SURROUNDINGS]
    if options.box or edge:
        box = Box.of(options.box) if options.box else _around(edge, zones)
        zones = [shared for zone in zones if (shared := zone.within(box))]
    made = blueprint.read(building, out)
    ground = Ground.measure(made.points, zones, parts.left_out, bodies, options.spacing)
    _print_fits(ground, parts)
    is_fine = not edge or _print_edge(ground, edge, volumes)
    target = options.to or out / "heights.toml"
    ground.heights.write(target, _heights_command(options))
    table = ground.heights.metres
    print(f"{target}: {table.size:,} places, {np.isnan(table).sum():,} of them empty")
    return 0 if is_fine else 1


def _around(edge: "list[Corner]", zones: list[Box]) -> Box:
    reach = np.array(edge)
    lower, upper = reach.min(axis=0) - _BEYOND, reach.max(axis=0) + _BEYOND
    low, high = min(zone.lower[2] for zone in zones), max(zone.upper[2] for zone in zones)
    return Box.of([*lower, low, *upper, high])


def _print_fits(ground: "Ground", parts: PartsList) -> None:
    """How near the table is to the points of each surface on the parts list."""
    everything = Box.of([-np.inf] * 3 + [np.inf] * 3)
    listed = [("All of it", everything)] + [
        (f"{entry.number} {entry.name}" + (f", {i} of {entry.count}" * (entry.count > 1)), place)
        for entry in parts.entries
        if entry.region is Region.SURROUNDINGS and entry.is_built
        if entry.seen is not Seen.INVENTED
        for i, place in enumerate(entry.places, 1)
        if place.size[:2].min() >= _WIDE
    ]
    print("The table against points of the scan that it was not made from:")
    fits = ground.fits([place for _, place in listed])
    for (name, _), fit in zip(listed, fits, strict=True):
        if fit:
            print(
                f"{name}: median {fit.median * 1000:.1f} mm, {fit.near:.0%} within 10 cm, "
                f"at one place they scatter over {fit.scatter * 1000:.0f} mm"
            )


def _print_edge(ground: "Ground", edge: "list[Corner]", volumes: Volumes) -> bool:
    """What an edge takes in. Returns whether all of its corners lie on scanned ground."""
    from rebuild.ground import FEW, SQUARE

    others = [
        zone
        for region, zones in volumes.zones.items()
        if region is not Region.SURROUNDINGS
        for zone in zones
    ]
    lower = np.min([zone.lower for zone in others], axis=0)
    upper = np.max([zone.upper for zone in others], axis=0)
    sides, outside = ground.inside(edge, Box.of([*lower, *upper]))
    for side in sides:
        print(
            f"{side.name}: {side.area:.0f} m² of ground, {100 * side.few:.1f} % of its squares of "
            f"{SQUARE * 100:.0f} cm have fewer than {FEW} points, {100 * side.none:.1f} % have none"
        )
    for found in outside:
        x, y = found.corner
        print(
            f"Corner {found.number} ({x:g}, {y:g}) lies outside: {found.distance:.1f} m from the "
            "nearest scanned ground"
        )
    if not outside:
        print("Every corner lies on scanned ground.")
    return not outside


def _edge(options: argparse.Namespace, volumes: Volumes) -> "list[Corner]":
    """The corners of the option, or those that the building records. None are fine as well."""
    given = options.edge
    if given is None:
        given = [number for corner in getattr(volumes.module, "EDGE", ()) for number in corner]
        if not given:
            return []
    if len(given) % 2 or len(given) < 6:
        raise InputError("an edge needs x and y of at least 3 corners, one after the other")
    return list(zip(map(float, given[::2]), map(float, given[1::2]), strict=True))


def _heights_command(options: argparse.Namespace) -> str:
    """What makes the same table again. An edge from volumes.py is not repeated."""
    words = ["python -m rebuild heights"]
    for name in ("box", "edge", "without"):
        if values := getattr(options, name):
            words += [f"--{name}", *(f"{value:g}" for value in values)]
    return " ".join([*words, f"--spacing {options.spacing:g}"])


def _trace(options: argparse.Namespace) -> int:
    from rebuild import tracing

    building, out = Building.read(options.building), _out(options)
    box = Box.of(options.box)
    view = View("trace", Side(options.side), box, options.scale or _fitting(options.side, box))
    scan = _scan_of(building, out, view)
    proposals = tracing.propose(scan, view)
    target = _drawing(out, options.side, box, "outlines").with_suffix(".toml")
    tracing.write(target, view.side, proposals)
    for number, found in enumerate(proposals, 1):
        width, height = found.size
        print(
            f"{number}. {found.kind}, {width:.2f} x {height:.2f} m, {len(found.points)} points, "
            f"colour {found.inside}, around it {found.around}"
        )
    wall = outlines.read(target, PartsList.read(building.parts), is_proposal=True)
    _save(tracing.draw(scan, view, wall.outlines), target.with_suffix(".png"))
    print(f"{len(proposals)} outlines were proposed, and nobody has looked at them: {target}")
    print(f"Beside the scan: {target.with_suffix('.png')}")
    return 0


def _outlines(options: argparse.Namespace) -> int:
    from rebuild import tracing

    building, out = Building.read(options.building), _out(options)
    parts = PartsList.read(building.parts)
    is_recorded = options.file.resolve().parent == building.outlines.resolve()
    wall = outlines.read(options.file, parts, is_proposal=not is_recorded)
    box = Box.of(options.box) if options.box else tracing.box_around(wall, parts)
    view = View("outlines", wall.side, box, options.scale or _fitting(wall.side, box))
    name = _drawing(out, wall.name, box, "outlines") if options.box and is_recorded else None
    target = options.to or name or out / "outlines" / f"{wall.name}.png"
    _save(tracing.draw(_scan_of(building, out, view), view, wall.outlines), target)
    print(f"{target}: {len(wall.outlines)} outlines, {view.scale:g} pixels for each metre")
    return 0


def _scan_of(building: Building, out: Path, view: View) -> "Image.Image":
    """A view of the scan in its own colours."""
    from PIL import Image

    from rebuild import blueprint, drawings
    from rebuild.drawings import Light, Shot

    file = blueprint.read(building, out).scan_file
    with TemporaryDirectory(prefix="rebuild-") as folder:
        path = Path(folder) / "scan.png"
        drawings.render(file, [Shot(view, Light.NONE, path)])
        with Image.open(path) as picture:
            return picture.copy()


def _save(picture: "Image.Image", target: Path) -> None:
    with explained(f"{target} could not be written"):
        target.parent.mkdir(parents=True, exist_ok=True)
        picture.save(target)


def _build(options: argparse.Namespace) -> int:
    building, out = Building.read(options.building), _out(options)
    church = assembly.build(building, out, options.twice)
    if options.twice:
        print("The second build shows no difference.")
    built = ", ".join(church.built) or "none"
    print(f"Built regions: {built}. Rough: {', '.join(r for r in Region if r in church.rough)}.")
    of_regions = ", ".join(f"{region} {church.seconds[region]:.1f}" for region in Region)
    print(f"Seconds: {of_regions}, and {church.seconds['rest']:.1f} for the rest.")
    count = len(church.surface.triangles)
    print(f"The church is ready: {out / assembly.FILE}, {count:,} triangles")
    return 0


def _film(options: argparse.Namespace) -> int:
    from rebuild import blueprint, drawings, film, floor
    from rebuild.drawings import Light

    building, out = Building.read(options.building), _out(options)
    only, light = options.only or (), Light(options.light) if options.light else None
    if options.scan:
        if light or options.kelvin:
            raise InputError(
                "the scan is drawn without any light. Leave out --light and --kelvin, or --scan"
            )
        shots = film.shots_of_scan(building, out, only)
        file, stands_on = blueprint.read(building, out).scan_file, None
    else:
        shots = film.shots(building, out, only, light, options.kelvin or ())
        file = out / assembly.FILE
        if not file.is_file():
            raise LidarTo3dError(f"{file} does not exist. Make it with: {assembly.BUILD_IT}")
        stands_on = floor.of(building, assembly.Church.read(out)) if building.floor else None
    if options.large:
        shots = film.large(shots)
    drawings.render(file, shots, stands_on)
    for shot in shots:
        print(shot.path)
    return 0


def _samples(options: argparse.Namespace) -> int:
    from rebuild import blueprint, samples

    building, out = Building.read(options.building), _out(options)
    listed = samples.read(building)
    drawn = samples.chosen(listed, options.only or ())
    if not drawn:
        raise LidarTo3dError(f"{building.folder / 'kit' / 'samples.py'} has no sample yet")
    is_copy = any(sample.place for sample in drawn)
    scan_file = blueprint.read(building, out).scan_file if is_copy else None
    samples.build(building, out, options.twice)
    if options.twice:
        print("The second build shows no difference.")
    samples.draw(drawn, out, scan_file)
    for sample in drawn:
        for kind in sample.pictures:
            print(samples.path(out / samples.FOLDER, sample, kind))
    print(f"The sheet: {samples.write_sheet(listed, out)}")
    return 0


def _check(options: argparse.Namespace) -> int:
    from rebuild import blueprint, checks

    building, out = Building.read(options.building), _out(options)
    made = blueprint.read(building, out)
    parts, church = PartsList.read(building.parts), assembly.Church.read(out)
    volumes, reasons = Volumes.read(building.volumes), read_reasons(building.reasons)
    only = Region(options.region) if options.region else None
    near = volumes.zones[only] if only else None
    cubes = (places for places, _ in made.points.each_cube(near))
    report = checks.examine(parts, volumes, reasons, church, cubes, only, building.rooms)
    target = out / (checks.REPORT_OF_ONE.format(only) if only else checks.REPORT)
    report.write(target)
    print("\n".join(checks.summary(report, parts)))
    print(f"The report: {target}", flush=True)
    if not options.without_pictures:
        checks.Pictures(out).draw(building, made)
        print(f"The pictures: {out / 'pictures'}")
    return 1 if report.open else 0


def _page(options: argparse.Namespace) -> int:
    from rebuild import blueprint, page

    building, out = Building.read(options.building), _out(options)
    written = page.write(building, blueprint.read(building, out), out, options.since)
    print(f"The page is ready: {written}")
    return 0


def _out(options: argparse.Namespace) -> Path:
    return options.out or Path("out") / options.building.resolve().name


def _fitting(side: str, box: Box) -> float:
    """The scale at which the longer side of a picture has as many pixels as is good to look at."""
    if not box.is_solid:
        raise InputError("--box needs x, y, z of the lower corner and then of the upper one")
    return round(_LONGER_SIDE / max(View("", Side(side), box, 1).metres), 2)


def _drawing(out: Path, name: str, box: Box, folder: str = "drawings") -> Path:
    """A name of its own for each place, so that no picture replaces another."""
    return out / folder / f"{name}_{'_'.join(f'{number:g}' for number in box.numbers)}.png"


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

    def add(name: str, function, text: str, writes: bool = True) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(function=function)
        command.add_argument(
            "--building",
            type=Path,
            default=CHURCH,
            metavar="FOLDER",
            help="the building's folder, by default the church's",
        )
        if writes:
            command.add_argument(
                "--out",
                type=Path,
                metavar="FOLDER",
                help="where results go, by default out/ and the name of the building's folder",
            )
        return command

    def add_box(
        command: argparse.ArgumentParser,
        is_required: bool = True,
        usual: str = "",
        has_scale: bool = True,
    ) -> None:
        command.add_argument(
            "--box",
            nargs=6,
            type=float,
            required=is_required,
            metavar=("X0", "Y0", "Z0", "X1", "Y1", "Z1"),
            help=f"what to show, in metres in the building's frame{usual}",
        )
        if not has_scale:
            return
        command.add_argument(
            "--scale",
            type=float,
            metavar="PIXELS",
            help=f"pixels for each metre; by default the longer side gets {_LONGER_SIDE}",
        )

    def add_target(command: argparse.ArgumentParser) -> None:
        command.add_argument("--to", type=Path, metavar="FILE", help="the PNG to write")

    def add_choice(command: argparse.ArgumentParser, choices: list[str]) -> None:
        command.add_argument("--of", choices=choices, default="scan", help="by default the scan")
        add_target(command)

    command = add(
        "frame", _frame, "measure the building's frame and compare it with the record", False
    )
    _add_files(command)
    command.add_argument("--write", action="store_true", help="record what was measured")

    command = add("blueprint", _blueprint, "make the blueprint: points, surface, views, sections")
    _add_files(command)

    command = add("view", _view, "draw a straight-on view of any box")
    command.add_argument("--side", choices=[str(side) for side in Side], required=True)
    command.add_argument("--grey", action="store_true", help="plain grey shapes, no colours")
    command.add_argument(
        "--points",
        action="store_true",
        help="draw the scan's own points instead of its mesh, which has no thin wires; a place "
        "without a point is magenta",
    )
    add_box(command)
    add_choice(command, ["scan", "rebuild"])

    command = add("section", _section, "draw a section through any box")
    command.add_argument(
        "--axis", choices=[str(axis) for axis in Axis], required=True, help="z gives a level one"
    )
    command.add_argument("--at", type=float, required=True, help="where, in metres on this axis")
    add_box(command)
    add_choice(command, ["scan", "rebuild", "both"])

    text = "measure the ground as a table of heights, and how much of it an edge takes in"
    command = add("heights", _heights, text)
    add_box(
        command,
        is_required=False,
        usual="; by default around the edge",
        has_scale=False,
    )
    command.add_argument(
        "--edge",
        nargs="+",
        type=float,
        metavar="X Y",
        help="the corners where the ground ends; by default EDGE of volumes.py",
    )
    command.add_argument(
        "--without",
        nargs="+",
        type=int,
        metavar="NUMBER",
        help="entries of the parts list that are built as bodies of their own, such as a raised "
        "path. Things that are left out never count",
    )
    command.add_argument(
        "--spacing", type=float, default=0.5, metavar="METRES", help="by default 0.5"
    )
    command.add_argument("--to", type=Path, metavar="FILE", help="the TOML file to write")

    text = "propose outlines of repairs from the colours of the scan, for you to correct"
    command = add("trace", _trace, text)
    command.add_argument("--side", choices=[str(side) for side in Side], required=True)
    add_box(command)

    text = "draw recorded or proposed outlines with their numbers, beside the scan"
    command = add("outlines", _outlines, text)
    command.add_argument("file", type=Path, metavar="FILE", help="the TOML file with the outlines")
    add_box(command, is_required=False, usual="; by default around all of the file's outlines")
    add_target(command)

    command = add("build", _build, "build the church file from the scripts")
    command.add_argument(
        "--twice", action="store_true", help="build it a second time and refuse any difference"
    )

    text = "draw the church from the film cameras, in the late afternoon and the overcast light"
    command = add("film", _film, text)
    command.add_argument("--only", nargs="+", metavar="NAME", help="only these cameras")
    command.add_argument("--light", choices=["afternoon", "overcast"], help="only this light")
    command.add_argument(
        "--kelvin",
        nargs="+",
        type=int,
        metavar="K",
        help="try the late afternoon with these temperatures of the sun, a picture for each; "
        "a lower one is warmer",
    )
    command.add_argument(
        "--scan",
        action="store_true",
        help="draw the scan from these cameras instead, in its own colours; needs no church",
    )
    command.add_argument(
        "--large",
        action="store_true",
        help="twice as wide and as high, with names that say so; slow without a graphics card",
    )

    text = "build the samples of the kit without any region, and draw them in both lights"
    command = add("samples", _samples, text)
    command.add_argument("--only", nargs="+", metavar="NAME", help="draw only these again")
    command.add_argument(
        "--twice", action="store_true", help="build them a second time and refuse any difference"
    )

    text = "compare the church with the parts list and the scan, and draw it from fixed cameras"
    command = add("check", _check, text)
    command.add_argument(
        "--region",
        choices=[str(region) for region in Region],
        help="check only this region, which is faster, and write a report of its own",
    )
    command.add_argument(
        "--without-pictures", action="store_true", help="leave the pictures as they are"
    )

    command = add("page", _page, "write the page on which the user reviews the list and the checks")
    command.add_argument(
        "--since",
        type=Path,
        metavar="FILE",
        help="the parts list that the user answered earlier: begin with what changed since",
    )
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
