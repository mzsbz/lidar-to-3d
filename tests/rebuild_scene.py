"""A small house in the frame of its building, its scan and its surface.

It is 6 m wide and 8 m deep, with walls of 4 m. The front is raised to 6 m and has a ledge. Two
bells hang behind the raised part, a lightning conductor runs up the left side, and the right side
has five windows, with a tree in front of the third.

A square of 20 cm has a known number of points: they are spread over a grid, each at a random
place in its own cell, and no corner of the house lies inside a square.
"""

from dataclasses import dataclass
from functools import cache
from io import BytesIO
from pathlib import Path

import numpy as np
import scans
from PIL import Image

from lidar_to_3d import glb, normals
from rebuild.building import turn

FOLDER = Path(__file__).with_name("small_house")

WIDTH, DEPTH, WALLS, RAISED = 6.0, 8.0, 4.0, 6.0

# How the scan lies: turned, and away from the origin.
FRONT = 44.3
ORIGIN = (200.0, -100.0, 50.0)

SQUARE = 0.2
# How many cells a square has along each side.
DENSE, ON_THE_LEDGE, ON_THE_GROUND = 13, 7, 5

type Vector = tuple[float, float, float]
type Numbers = tuple[float, float, float, float, float, float]

LEDGE: Numbers = (-3, -0.4, 2.8, 3, 0, 3.0)
BELLS = [(-1.5, 1.4, 5.0), (1.5, 1.4, 5.0)]
BELL_RADIUS = 0.3
CONDUCTOR: Numbers = (-3.06, 2.0, 0, -3.0, 2.06, 5.0)
WINDOWS: list[Numbers] = [(3.0, y, 1.4, 3.06, y + 0.8, 2.6) for y in (1.0, 2.4, 3.8, 5.2, 6.6)]
TREE, TREE_RADIUS = (5.0, 4.2, 2.0), 1.2
GROUND: Numbers = (-7, -6, 0, 7, 12, 0)

COLOURS = {
    "walls": (235, 225, 200),
    "roof": (170, 70, 50),
    "ledge": (60, 90, 200),
    "bells": (200, 160, 40),
    "conductor": (40, 40, 40),
    "windows": (30, 120, 130),
    "tree": (40, 140, 40),
    "ground": (130, 125, 120),
}


@dataclass(frozen=True)
class Surface:
    """Triangles, counter-clockwise from outside, and points of the scan on them."""

    vertices: np.ndarray
    triangles: np.ndarray
    points: np.ndarray


def panel(corner, side, other, cells: int = DENSE) -> Surface:
    """A rectangle that faces along side x other."""
    corner, side, other = (np.array(v, dtype=float) for v in (corner, side, other))
    along, across = (
        max(1, round(float(np.linalg.norm(edge)) / SQUARE * cells)) for edge in (side, other)
    )
    u, v = (a.ravel() for a in np.meshgrid(np.arange(along), np.arange(across)))
    # Away from the borders of a cell, so that rounding moves no point into the next one.
    jitter = np.random.default_rng([along, across]).uniform(0.05, 0.95, (2, len(u)))
    points = (
        corner + np.outer((u + jitter[0]) / along, side) + np.outer((v + jitter[1]) / across, other)
    )
    vertices = np.array([corner, corner + side, corner + side + other, corner + other])
    return Surface(vertices, np.array([[0, 1, 2], [0, 2, 3]]), points)


def join(surfaces: list[Surface]) -> Surface:
    starts = np.cumsum([0, *(len(s.vertices) for s in surfaces)])
    return Surface(
        np.concatenate([s.vertices for s in surfaces]),
        np.concatenate([s.triangles + start for s, start in zip(surfaces, starts, strict=False)]),
        np.concatenate([s.points for s in surfaces]),
    )


def slab(numbers: Numbers, without: str = "", cells: int = DENSE) -> Surface:
    """A box, without the sides whose letter is given: left, right, front, back, down, up."""
    x0, y0, z0, x1, y1, z1 = numbers
    w, d, h = x1 - x0, y1 - y0, z1 - z0
    sides: dict[str, tuple[Vector, Vector, Vector]] = {
        "l": ((x0, y1, z0), (0, -d, 0), (0, 0, h)),
        "r": ((x1, y0, z0), (0, d, 0), (0, 0, h)),
        "f": ((x0, y0, z0), (w, 0, 0), (0, 0, h)),
        "b": ((x1, y1, z0), (-w, 0, 0), (0, 0, h)),
        "d": ((x0, y1, z0), (w, 0, 0), (0, -d, 0)),
        "u": ((x0, y0, z1), (w, 0, 0), (0, d, 0)),
    }
    return join([panel(*edges, cells) for name, edges in sides.items() if name not in without])


def ball(centre, radius: float) -> Surface:
    """Its triangles are at most 3 mm inside the ball for a radius of 1.2 m."""
    around, up = 48, 24
    turns = np.arange(around) / around * 2 * np.pi
    tilt = np.arange(1, up) / up * np.pi
    ring = np.stack([np.cos(turns), np.sin(turns), np.zeros(around)], axis=1)
    rings = [ring * np.sin(t) - [0, 0, np.cos(t)] for t in tilt]
    vertices = np.concatenate([[[0, 0, -1]], *rings, [[0, 0, 1]]])
    here = np.arange(around)
    beside = (here + 1) % around
    triangles = [np.stack([np.zeros_like(here), 1 + beside, 1 + here], axis=1)]
    for i in range(up - 2):
        a, b = 1 + i * around + here, 1 + i * around + beside
        triangles += [np.stack([a, b, b + around], 1), np.stack([a, b + around, a + around], 1)]
    last = 1 + (up - 2) * around
    triangles.append(np.stack([last + here, last + beside, np.full(around, len(vertices) - 1)], 1))
    count = int(4 * np.pi * radius**2 / SQUARE**2 * DENSE**2)
    directions = np.random.default_rng(count).normal(size=(count, 3))
    directions /= np.linalg.norm(directions, axis=1, keepdims=True)
    centre = np.array(centre)
    return Surface(
        centre + radius * vertices, np.concatenate(triangles), centre + radius * directions
    )


@cache
def things() -> dict[str, Surface]:
    """Everything that the scan shows, in the frame."""
    half = WIDTH / 2
    ground = slab(GROUND, "lrfbd", ON_THE_GROUND)
    under = (np.abs(ground.points[:, 0]) < half) & (np.abs(ground.points[:, 1] - 4) < DEPTH / 2)
    return {
        "walls": join(
            [
                slab((-half, 0, 0, half, DEPTH, WALLS), "du"),
                slab((-half, 0, WALLS, half, 0.4, RAISED), "d"),
            ]
        ),
        "roof": slab((-half, 0.4, WALLS, half, DEPTH, WALLS), "lrfbd"),
        "ledge": slab(LEDGE, "b", ON_THE_LEDGE),
        "bells": join([ball(centre, BELL_RADIUS) for centre in BELLS]),
        "conductor": slab(CONDUCTOR, "rd"),
        "windows": join([slab(window, "l") for window in WINDOWS]),
        "tree": ball(TREE, TREE_RADIUS),
        "ground": Surface(ground.vertices, ground.triangles, ground.points[~under]),
    }


def to_scan(places: np.ndarray) -> np.ndarray:
    """From the frame to where the scan has them."""
    return (np.asarray(places, dtype=float) + ORIGIN) @ turn(FRONT)


def points() -> np.ndarray:
    return np.concatenate([thing.points for thing in things().values()])


def colours() -> np.ndarray:
    return np.concatenate(
        [np.tile(COLOURS[name], (len(s.points), 1)) for name, s in things().items()]
    ).astype(np.uint8)


def write_scan(path: Path, not_finite: int = 0) -> Path:
    """The scan. Of the points without a position, one is the first and one the last."""
    places, looks = to_scan(points()), colours()
    if not_finite:
        at = np.linspace(0, len(places), not_finite).astype(int)
        lost = np.full((not_finite, 3), 7.0)
        lost[np.arange(not_finite), np.arange(not_finite) % 3] = np.nan
        places, looks = np.insert(places, at, lost, axis=0), np.insert(looks, at, 9, axis=0)
    return scans.write(path, scans.columns(places, looks), "binary_little_endian")


def write_model(path: Path) -> Path:
    """The surface as the pipeline exports it: near zero, moved back by the file."""
    names = list(things())
    surface = join(list(things().values()))
    vertices = to_scan(surface.vertices)
    shift = tuple(np.round(vertices.mean(axis=0)).tolist())
    vertices = vertices - shift
    # One block of 8 x 8 pixels for each colour, which every corner of the thing points at.
    blocks = np.array([COLOURS[name] for name in names], dtype=np.uint8)[None]
    picture = BytesIO()
    Image.fromarray(blocks.repeat(8, axis=0).repeat(8, axis=1)).save(picture, "JPEG", quality=95)
    counts = [len(thing.triangles) for thing in things().values()]
    block = np.repeat(np.arange(len(names)), counts)
    uvs = np.stack([(block + 0.5) / len(names), np.full(len(block), 0.5)], axis=1)
    glb.write(
        path,
        vertices,
        surface.triangles,
        uvs[:, None].repeat(3, axis=1),
        picture.getvalue(),
        normals.smooth(vertices, surface.triangles),
        shift,
    )
    return path
