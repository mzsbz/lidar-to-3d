"""The weather vanes on the rods. Runs in Blender only.

Entry 222 of the parts list. Three scans saw them at different angles, and on both towers the points
draw the same figure: a sheet of metal with two openings, which hangs beside its rod between two
rings. What it shows cannot be read. Only few points show the strip along its lower opening.
"""

import numpy as np

from rebuild.church import kit
from rebuild.church.kit.faces import curve
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.relief import Layer, Pair, relief
from rebuild.church.towers.measures import Measures, Place, Vane
from rebuild.for_blender.site import Site
from rebuild.shapes import tube
from rebuild.volumes import Shape

# fmt: off
# Metres away from the rod, and up.
_FIGURE = (
    (0.008, 1.048), (0.055, 1.049), (0.082, 1.051), (0.094, 1.067), (0.101, 1.090), (0.102, 1.122),
    (0.108, 1.137), (0.132, 1.141), (0.150, 1.160), (0.166, 1.190), (0.172, 1.212), (0.170, 1.250),
    (0.176, 1.270), (0.184, 1.254), (0.190, 1.230), (0.197, 1.209), (0.212, 1.204), (0.230, 1.198),
    (0.249, 1.183), (0.264, 1.162), (0.268, 1.143), (0.264, 1.118), (0.263, 1.100), (0.274, 1.082),
    (0.290, 1.074), (0.318, 1.076), (0.345, 1.084), (0.360, 1.098), (0.374, 1.113), (0.390, 1.128),
    (0.405, 1.124), (0.394, 1.100), (0.374, 1.088), (0.356, 1.073), (0.335, 1.060), (0.318, 1.041),
    (0.290, 1.025), (0.262, 1.008), (0.246, 0.988), (0.226, 0.975), (0.219, 0.945), (0.220, 0.905),
    (0.236, 0.892), (0.240, 0.862), (0.231, 0.842), (0.224, 0.812), (0.214, 0.785), (0.200, 0.770),
    (0.182, 0.746), (0.166, 0.727), (0.150, 0.724), (0.128, 0.733), (0.130, 0.742), (0.150, 0.752),
    (0.160, 0.775), (0.154, 0.793), (0.130, 0.799), (0.104, 0.826), (0.085, 0.842), (0.074, 0.890),
    (0.068, 0.935), (0.066, 0.958), (0.045, 0.975), (0.008, 0.985),
)
_OPENINGS = (
    (
        (0.183, 1.178), (0.178, 1.150), (0.170, 1.120), (0.166, 1.100), (0.174, 1.068),
        (0.172, 1.040), (0.186, 1.022), (0.203, 1.018), (0.216, 1.030), (0.222, 1.050),
        (0.236, 1.056), (0.246, 1.080), (0.246, 1.110), (0.250, 1.140), (0.238, 1.162),
        (0.220, 1.178), (0.200, 1.186),
    ),
    (
        (0.092, 0.958), (0.125, 0.975), (0.155, 0.985), (0.172, 0.975), (0.163, 0.948),
        (0.162, 0.915), (0.178, 0.895), (0.184, 0.870), (0.198, 0.855), (0.200, 0.826),
        (0.190, 0.808), (0.160, 0.808), (0.140, 0.818), (0.114, 0.848), (0.101, 0.875),
        (0.090, 0.915),
    ),
)
# fmt: on
_THICK = 0.004
_BESIDE = 0.015  # from the middle of the rod to the middle of the sheet, which lies on the sleeve
_SLEEVE, _RING, _RING_HIGH = 0.016, 0.021, 0.02  # two radii, and how high a ring is
_FINER = 3  # pieces from one place of an outline to the next


def build(site: Site, tower: Measures) -> None:
    vane = tower.vane

    def around(name: str, low: float, high: float, radius: float) -> Shape:
        return tube(name, [_on_the_rod(tower, low), _on_the_rod(tower, high)], radius, 14)

    shapes = [_sheet(tower), around("Sleeve", *_sleeve(vane), _SLEEVE)]
    for up in vane.collars:
        shapes.append(around("Ring", up - _RING_HIGH / 2, up + _RING_HIGH / 2, _RING))
    thing = made(joined("Vane", shapes), kit.Material.BARE_METAL)
    site.add(thing, f"Weather vane of the {tower.name} tower", entry=222, seen="partly seen")


def _sleeve(vane: Vane) -> Pair:
    """Where the sleeve that turns with the sheet begins and ends: between the two highest rings."""
    low, high = sorted(vane.collars)[-2:]
    return low, high


def _on_the_rod(tower: Measures, up: float) -> Place:
    x, y, z = np.array([*tower.rod.lower[:-1], *tower.rod.upper[1:]]).T
    return float(np.interp(up, z, x)), float(np.interp(up, z, y)), up


def _sheet(tower: Measures) -> Shape:
    vane = tower.vane
    layers = [Layer(_round(_FIGURE), 0.0), *(Layer(_round(gap), None) for gap in _OPENINGS)]
    flat = relief("Sheet", layers, _THICK)
    away, back, up = flat.vertices.T
    x, y, _ = _on_the_rod(tower, sum(_sleeve(vane)) / 2)
    way, aside = np.radians(vane.way), back - _THICK / 2 - _BESIDE
    return Shape(
        "Sheet",
        np.column_stack(
            [
                x + away * np.cos(way) - aside * np.sin(way),
                y + away * np.sin(way) + aside * np.cos(way),
                vane.foot + up,
            ]
        ),
        flat.faces,
    )


def _round(outline: tuple[Pair, ...]) -> list[Pair]:
    """The same closed outline without bends."""
    places, count = np.array(outline), len(outline)
    around = np.concatenate([places[-2:], places, places[:3]])
    at = np.arange(count * _FINER) / _FINER
    return [(x, z) for x, z in curve(at + 2, np.arange(len(around)), around).tolist()]
