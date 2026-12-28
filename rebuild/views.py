"""What a picture shows, as plain data: which place is on which pixel is a calculation."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import numpy as np

from rebuild.box import Box, Position
from rebuild.region import Region


class Side(StrEnum):
    """From where a straight-on view looks. Its values are used in building.toml."""

    FRONT = "front"
    BACK = "back"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"

    @property
    def outwards(self) -> np.ndarray:
        """From the building to the viewer."""
        return np.array(_AXES[self][0], dtype=float)

    @property
    def right(self) -> np.ndarray:
        """What points to the right in the picture."""
        return np.array(_AXES[self][1], dtype=float)

    @property
    def up(self) -> np.ndarray:
        """What points up in the picture."""
        return np.array(_AXES[self][2], dtype=float)

    @property
    def shown(self) -> list[int]:
        """The two axes of the building that it shows, in the order x, y, z."""
        return np.flatnonzero(self.outwards == 0).tolist()

    def flat(self, places: np.ndarray) -> np.ndarray:
        """Only these two coordinates of places in the building."""
        return np.asarray(places, dtype=float)[..., self.shown]

    def deep(self, points: np.ndarray) -> np.ndarray:
        """Places in the building again, with 0 for the coordinate that it does not show."""
        points = np.asarray(points, dtype=float)
        places = np.zeros((*points.shape[:-1], 3))
        places[..., self.shown] = points
        return places


_AXES = {
    Side.FRONT: ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
    Side.BACK: ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    Side.LEFT: ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
    Side.RIGHT: ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    Side.TOP: ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
}


class Axis(StrEnum):
    """What a section is cut across. `z` gives a level one."""

    X = "x"
    Y = "y"
    Z = "z"

    @property
    def number(self) -> int:
        return list(Axis).index(self)

    @property
    def side(self) -> Side:
        """From where a section is drawn."""
        return {Axis.X: Side.RIGHT, Axis.Y: Side.FRONT, Axis.Z: Side.TOP}[self]


@dataclass(frozen=True)
class View:
    """A straight-on view of a box. Nothing outside the box is in it."""

    name: str
    side: Side
    box: Box
    scale: float  # pixels per metre
    region: Region | None = None  # which it shows closely. None: the whole building

    @property
    def metres(self) -> tuple[float, float]:
        """The width and height of what the picture shows."""
        return tuple(float(abs(self.box.size @ d)) for d in (self.side.right, self.side.up))  # pyright: ignore[reportReturnType]

    @property
    def size(self) -> tuple[int, int]:
        """The picture's width and height in pixels."""
        width, height = (max(1, round(length * self.scale)) for length in self.metres)
        return width, height

    @property
    def _left_top(self) -> np.ndarray:
        """The place in the upper left corner of the picture, along the picture's two axes."""
        corners = np.array([self.box.lower, self.box.upper])
        return np.array([(corners @ self.side.right).min(), (corners @ self.side.up).max()])

    def pixels(self, places: np.ndarray) -> np.ndarray:
        """Where places are in the picture: n x 2, from its upper left corner."""
        places = np.asarray(places, dtype=float)
        across, up = places @ self.side.right, places @ self.side.up
        left, top = self._left_top
        return np.stack([across - left, top - up], axis=-1) * self.scale

    def places(self, pixels: np.ndarray) -> np.ndarray:
        """The way back: the two coordinates that the side shows, for each place in the picture."""
        across, down = np.moveaxis(np.asarray(pixels, dtype=float) / self.scale, -1, 0)
        left, top = self._left_top
        places = np.multiply.outer(across + left, self.side.right)
        return self.side.flat(places + np.multiply.outer(top - down, self.side.up))

    def record(self) -> dict[str, Any]:
        """For JSON: what the picture shows, and how a pixel gets its place."""
        left, top = self._left_top
        return {
            "name": self.name,
            "side": str(self.side),
            "box": self.box.numbers,
            "scale": self.scale,
            "size": list(self.size),
            "right": self.side.right.tolist(),
            "up": self.side.up.tolist(),
            "left_top": [float(left), float(top)],
        }

    def for_blender(self) -> dict[str, Any]:
        """The camera at the box's near face, which sees as far as the box is deep."""
        outwards = self.side.outwards
        width, height = self.size
        return {
            "position": (self.box.middle + outwards * abs(self.box.size @ outwards) / 2).tolist(),
            "right": self.side.right.tolist(),
            "up": self.side.up.tolist(),
            "size": [width, height],
            "metres": max(width, height) / self.scale,  # Blender counts along the longer side
            "depth": float(abs(self.box.size @ outwards)),
        }


@dataclass(frozen=True)
class Section:
    """A straight cut. The box says how far it reaches to the sides."""

    name: str
    axis: Axis
    at: float
    box: Box
    scale: float

    @property
    def view(self) -> View:
        """Where the drawing has each place."""
        return View(self.name, self.axis.side, self.box, self.scale)


@dataclass(frozen=True)
class Camera:
    """A fixed camera as in a photograph."""

    name: str
    position: Position
    target: Position
    lens: float  # millimetres, for a sensor of 36
    size: tuple[int, int]
    # Where the afternoon sun stands as seen from the building, as x and y. None: where it usually
    # does. Only a film camera has one.
    sun: tuple[float, float] | None = None

    def record(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "position": list(self.position),
            "target": list(self.target),
            "lens": self.lens,
            "size": list(self.size),
        }

    def for_blender(self) -> dict[str, Any]:
        forwards = np.subtract(self.target, self.position)
        forwards = forwards / np.linalg.norm(forwards)
        right = np.cross(forwards, (0, 0, 1))
        right = right / np.linalg.norm(right)
        return {
            "position": list(self.position),
            "right": right.tolist(),
            "up": np.cross(right, forwards).tolist(),
            "size": list(self.size),
            "lens": self.lens,
            "sun": self.sun,
        }
