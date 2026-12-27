"""The mean surface of a part whose relief is finer than the scan shows. Runs in Blender only.

The waves of roof tiles are one: they are invented, and the checks measure such a roof at the
surface around which the waves go up and down.
"""

from typing import Any

import numpy as np

from rebuild.volumes import Shape

_KEY = "mean surface"


def state(thing: Any, surface: Shape) -> None:
    """Say what the checks measure in place of the object, in its own coordinates.

    It is a sheet that faces outwards and covers the whole object. The build stops when any place
    of the object lies more than 6 cm from it. The object itself stays as it is.
    """
    thing[_KEY] = {
        "places": surface.vertices.astype(float).ravel().tolist(),
        "triangles": surface.triangles.astype(int).ravel().tolist(),
    }


def stated(thing: Any) -> tuple[np.ndarray, np.ndarray] | None:
    """Its places and the corners of its triangles, if the object states one."""
    said = thing.get(_KEY)
    if said is None:
        return None
    places, triangles = (np.array(said[key].to_list()) for key in ("places", "triangles"))
    return places.reshape(-1, 3), triangles.reshape(-1, 3).astype(np.int32)
