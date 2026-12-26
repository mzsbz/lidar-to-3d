"""Church files made without Blender, for the tests of what reads them."""

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np
import rebuild_scene as scene
from rebuild_scene import Surface

from rebuild import surface
from rebuild.assembly import Church, Part
from rebuild.parts import Region


@dataclass(frozen=True)
class Made:
    """One part. Without an entry and not rough it has to have a parent."""

    name: str
    region: str
    shape: Surface | None = None
    entry: int | None = None
    seen: str = "seen"
    parent: str | None = None
    rough: bool = False
    materials: list[str] = field(default_factory=list)
    values: dict[str, str] = field(default_factory=dict)


def church(parts: Sequence[Made], materials: dict[str, Any] | None = None) -> Church:
    """The parts below the tops of the five regions, as the build gives them."""
    listed = [
        Part(region.shown, None, str(region), None, None, None, False, []) for region in Region
    ]
    things: dict[str, tuple[int, str]] = {}
    shapes = []
    for made in parts:
        entry, thing = made.entry, made.name
        if made.parent in things and entry in (None, things[made.parent][0]):
            entry, thing = things[made.parent]
        if entry is not None:
            things[made.name] = entry, thing
        listed.append(
            Part(
                name=made.name,
                parent=made.parent or Region(made.region).shown,
                region=made.region,
                entry=None if made.rough else entry,
                seen=None if made.rough else made.seen,
                thing=None if made.rough else thing,
                rough=made.rough,
                materials=made.materials,
                values=made.values,
            )
        )
        if made.shape is not None:
            shapes.append((len(listed) - 1, made.shape))
    whole = scene.join([shape for _, shape in shapes])
    owners = [np.full(len(shape.triangles), number, np.int32) for number, shape in shapes]
    return Church(
        listed,
        materials or {},
        surface.Surface(whole.vertices.astype(np.float32), whole.triangles.astype(np.int32)),
        np.concatenate(owners),
    )


def write(made: Church, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(
        folder / "church.npz",
        vertices=made.surface.vertices,
        triangles=made.surface.triangles,
        part=made.part_of,
    )
    summary = {"parts": [asdict(part) for part in made.parts], "materials": made.materials}
    (folder / "church.json").write_text(json.dumps(summary))


def built_house() -> list[Made]:
    """The small house as it should be built. Only the ground is still rough."""
    half = scene.WIDTH / 2

    def body(numbers: scene.Numbers) -> Surface:
        return scene.slab(numbers, cells=1)

    return [
        Made("Front wall", "front", body((-half, 0, 0, half, 0.4, 6)), 6),
        Made("Ledge", "front", body(scene.LEDGE), 1),
        Made("Door handle", "front", body((0.9, -0.05, 1, 1, 0, 1.1)), 10, "invented"),
        *(
            Made(f"Bell {i}", "towers", scene.ball(centre, scene.BELL_RADIUS), 2)
            for i, centre in enumerate(scene.BELLS, 1)
        ),
        Made("Side walls", "nave", body((-half, 0.4, 0, half, 7.5, 3.9)), 7),
        Made("Roof", "nave", body((-half, 0.4, 3.9, half, 7.5, 4)), 8),
        Made("Conductor", "nave", body(scene.CONDUCTOR), 3, "partly seen"),
        *(
            Made(f"Window {i}", "nave", body(window), 4)
            for i, window in enumerate(scene.WINDOWS, 1)
        ),
        Made("Back wall", "rear_wing", body((-half, 7.5, 0, half, 8, 4)), 11),
        Made("Rough ground", "surroundings", body((-7, -6, -0.2, 7, 12, 0)), rough=True),
    ]


def changed(parts: list[Made], name: str, **changes: Any) -> list[Made]:
    """The same parts, one of them changed."""
    assert name in [made.name for made in parts]
    return [replace(made, **changes) if made.name == name else made for made in parts]


def moved(shape: Surface, x: float = 0, y: float = 0, z: float = 0) -> Surface:
    return replace(shape, vertices=shape.vertices + np.array([x, y, z]))
