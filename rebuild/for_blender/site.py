"""What a region's script gets from the build. Runs in Blender only."""

from collections.abc import Mapping
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.heights import Heights
from rebuild.outlines import Wall
from rebuild.parts import Region, Seen
from rebuild.tables import one_of
from rebuild.volumes import Shape


class RefusedError(Exception):
    """What a region did is not allowed. The message says what to do instead."""


class Site:
    """Where one region is built.

    The region makes its objects in any way it likes and hands each one over with :meth:`add`.
    """

    def __init__(
        self,
        region: Region,
        volumes: Any,
        walls: Mapping[str, Wall],
        heights: Mapping[str, Heights] | None = None,
    ) -> None:
        self.region = region
        self._walls = walls
        self._heights = heights or {}
        self.volumes = volumes  # the module, with the shared dimensions
        self.parts: list[Any] = []
        self._collection = bpy.data.collections.new(region.shown)
        bpy.context.scene.collection.children.link(self._collection)
        self.top = bpy.data.objects.new(region.shown, None)
        self._collection.objects.link(self.top)
        # What each part says itself. The rest comes from the part above it.
        self.entries: dict[str, int] = {}
        self._seen: dict[str, Seen] = {}
        self._moved: set[Any] = set()  # what was handed over since the last update of the scene

    def outlines(self, wall: str) -> Wall:
        """The marks of a wall, by the name of its file, for `marks.put`."""
        return _wall(f"the region '{self.region}'", self._walls, wall)

    def heights(self, name: str) -> Heights:
        """A measured table of heights of the ground, by the name of its file."""
        if name not in self._heights:
            names = ", ".join(self._heights) or "none"
            raise RefusedError(
                f"the region '{self.region}' asks for the heights '{name}'. There are {names}. "
                "Each table has a file in heights/"
            )
        return self._heights[name]

    def add(
        self,
        thing: Any,
        name: str,
        entry: int | None = None,
        seen: str | None = None,
        parent: Any = None,
    ) -> Any:
        """Hand over an object under its final name, and get it back.

        `entry` is the number on the parts list. It stands on the topmost object of a thing, and
        everything below inherits it, as it does `seen`: 'seen', 'partly seen' or 'invented'.
        The object stays where it is in the world.
        """
        where = f"the part '{name}' of the region '{self.region}'"
        if not name.strip():
            raise RefusedError(f"a part of the region '{self.region}' has no name")
        if thing in self.parts:
            raise RefusedError(f"{where} was handed over before, as '{thing.name}'")
        other = bpy.data.objects.get(name)
        if other is not None and other is not thing:
            raise RefusedError(f"{where} has a name that another object has already")
        if parent is not None and parent not in self.parts:
            raise RefusedError(f"{where} has a parent that was not handed over before it")
        if entry is not None and (not isinstance(entry, int) or isinstance(entry, bool)):
            raise RefusedError(f"{where} has the entry {entry!r}, which is not a number")
        if seen is not None and seen not in list(Seen):
            raise RefusedError(f"{where} has seen={seen!r}, and it has to be {one_of(Seen)}")
        thing.name = name
        if thing.name != name:
            raise RefusedError(f"{where} has a name that is too long for Blender")
        self._place(thing, self.top if parent is None else parent)
        self.parts.append(thing)
        if entry is not None:
            self.entries[name] = entry
        if seen is not None:
            self._seen[name] = Seen(seen)
        return thing

    def _place(self, thing: Any, parent: Any) -> None:
        for collection in list(thing.users_collection):
            collection.objects.unlink(thing)
        self._collection.objects.link(thing)
        # An update looks at the whole scene. For each of 2,000 parts that took longer than to build
        # them, so there is one only where Blender does not know yet how a part lies.
        if parent in self._moved or thing.parent in self._moved or not _is_known(thing):
            bpy.context.view_layer.update()
            self._moved.clear()
        where = thing.matrix_world.copy() if thing.parent else thing.matrix_basis.copy()
        thing.parent = parent
        thing.matrix_parent_inverse = parent.matrix_world.inverted()
        thing.matrix_world = where
        self._moved.add(thing)

    def add_rough(self, shape: Shape) -> None:
        """One of the shapes that stand in for the region."""
        thing = mesh_object(shape)
        thing["rough"] = True
        self._place(thing, self.top)
        self.parts.append(thing)

    def mark(self, thing: Any) -> tuple[int, Seen, str]:
        """The number and the mark of a part, its own or inherited, and the topmost object of the
        thing it belongs to."""
        entry = seen = None
        belongs_to = ""
        above = thing
        while above is not None and above is not self.top:
            if entry is None and above.name in self.entries:
                entry, belongs_to = self.entries[above.name], above.name
            if seen is None:
                seen = self._seen.get(above.name)
            above = above.parent
        # The topmost object with the same number, so that a repeated number below it is no
        # second thing.
        above = bpy.data.objects.get(belongs_to) if belongs_to else None
        while above is not None and above is not self.top:
            if self.entries.get(above.name) == entry:
                belongs_to = above.name
            above = above.parent
        for value, what in ((entry, "a number of the parts list"), (seen, "a mark for 'seen'")):
            if value is None:
                raise RefusedError(
                    f"the part '{thing.name}' of the region '{self.region}' has not got {what}, "
                    "and neither has a part above it"
                )
        assert entry is not None and seen is not None
        return entry, seen, belongs_to


class Stage:
    """Where one sample of the kit is built. It gets no measures, since a sample is no region."""

    def __init__(self, name: str, walls: Mapping[str, Wall]) -> None:
        self.name = name
        self._tops: list[Any] = []
        self._walls = walls
        self._collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self._collection)

    def outlines(self, wall: str) -> Wall:
        """The marks of a wall, by the name of its file, for `marks.put`."""
        return _wall(f"the sample '{self.name}'", self._walls, wall)

    def add(self, thing: Any, name: str) -> Any:
        """Hand over an object with everything below it, and get it back."""
        where = f"the part '{name}' of the sample '{self.name}'"
        if thing in self._tops:
            raise RefusedError(f"{where} was handed over before, as '{thing.name}'")
        thing.name = name
        if thing.name != name:
            raise RefusedError(f"{where} has a name that another object has, or that is too long")
        self._tops.append(thing)
        return thing

    def gather(self) -> list[Any]:
        """Everything that was handed over and what is below it, now in the sample's collection."""
        result = []
        for top in self._tops:
            result += [thing for thing in (top, *top.children_recursive) if thing not in result]
        for thing in result:
            for collection in list(thing.users_collection):
                collection.objects.unlink(thing)
            self._collection.objects.link(thing)
        return result


def _is_known(thing: Any) -> bool:
    """Whether Blender knows where an object is. One without a parent tells it by itself."""
    if thing.parent is None:
        return True
    there = thing.parent.matrix_world @ thing.matrix_parent_inverse @ thing.matrix_basis
    return np.allclose(np.array(thing.matrix_world), np.array(there), rtol=0, atol=1e-6)


def world_places(thing: Any) -> np.ndarray:
    """Where the corners of a mesh are in the world: `matrix_world @ corner.co` for all of them,
    with the same numbers to the last digit. Whoever moved the object has to update the scene."""
    own = np.empty(3 * len(thing.data.vertices), np.float32)
    thing.data.vertices.foreach_get("co", own)
    matrix = np.array(thing.matrix_world, np.float32)[:3]
    # Blender multiplies in single precision and adds in double.
    x, y, z = np.moveaxis((own.reshape(-1, 1, 3) * matrix[:, :3]).astype(float), 2, 0)
    return (x + y + z + matrix[:, 3]).astype(np.float32).astype(float)


def _wall(who: str, walls: Mapping[str, Wall], name: str) -> Wall:
    if name not in walls:
        there_are = f"There are {', '.join(walls)}" if walls else "There are none"
        raise RefusedError(
            f"{who} asks for the outlines of the wall '{name}'. {there_are}. "
            "Each wall has a file in outlines/"
        )
    return walls[name]


def mesh_object(shape: Shape) -> Any:
    """A new object with a shape's faces. A region still has to hand it over."""
    mesh = bpy.data.meshes.new(shape.name)
    mesh.from_pydata(shape.vertices.tolist(), [], [list(face) for face in shape.faces])
    if mesh.validate():
        raise RefusedError(f"the shape '{shape.name}' is not valid")
    thing = bpy.data.objects.new(shape.name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing
