"""Where the plaster broke off at the back left corner of the rear wing. Runs in Blender only.

Entry 159 of the parts list. The narrow moulding ends here in a wedge of rough cement, and beyond it
the coat is gone up to the corner. How deep that is comes from the points: 10 to 17 mm at y 46.83 to
47.47, z 6.40 to 6.52, and 50 to 60 mm in the small hole at the corner itself.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, worn_plaster
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Pair
from rebuild.church.rear_wing import left
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.volumes import Shape

# The broken part along y: its foot and its top, and by how many millimetres it lies behind the
# paint at its foot, in the middle and at the top.
_BROKEN = (
    (46.775, 6.452, 6.468, 4, 5, 4), (46.800, 6.412, 6.512, 12, 13, 12),
    (46.860, 6.398, 6.515, 16, 13, 14), (46.950, 6.400, 6.522, 13, 12, 14),
    (47.080, 6.401, 6.525, 17, 13, 11), (47.200, 6.399, 6.518, 16, 12, 10),
    (47.300, 6.402, 6.532, 13, 12, 13), (47.360, 6.400, 6.548, 16, 13, 11),
    (47.390, 6.399, 6.612, 20, 14, 10), (47.460, 6.396, 6.618, 18, 13, 9),
    (47.500, 6.390, 6.578, 20, 12, 9), (47.550, 6.386, 6.545, 24, 13, 9),
    (47.610, 6.384, 6.520, 26, 14, 9), (47.750, 6.384, 6.505, 26, 14, 9),
)  # fmt: skip
_HOLE: Sequence[Pair] = (
    (47.75, 6.345), (47.60, 6.338), (47.55, 6.345), (47.51, 6.372), (47.50, 6.395), (47.55, 6.405),
    (47.60, 6.402), (47.75, 6.405),
)  # fmt: skip
_HOLE_DEEP = 0.055
_CORNER = 47.6  # beyond it the wall has no measured face
_BEFORE = 0.2  # how far the bodies that are cut away reach out of the wall
_BEHIND = -0.02
_STEP, _UNEVEN, _SEED = 0.015, 0.0022, 1591  # of the wedge, in metres

# The wedge: y, and its corners from below as z and how far they stand before the wall.
_WEDGE = (
    (46.500, (6.362, 0.002), (6.400, 0.012), (6.440, 0.022), (6.484, 0.034), (6.504, 0.004)),
    (46.590, (6.364, 0.002), (6.400, 0.009), (6.440, 0.018), (6.482, 0.033), (6.502, 0.003)),
    (46.670, (6.370, 0.001), (6.402, 0.010), (6.442, 0.019), (6.483, 0.033), (6.500, 0.003)),
    (46.735, (6.376, 0.001), (6.406, 0.012), (6.440, 0.019), (6.478, 0.032), (6.498, 0.002)),
    (46.785, (6.410, 0.000), (6.420, 0.004), (6.446, 0.009), (6.468, 0.012), (6.486, 0.001)),
)


def cuts(deeper: float = 0.0) -> list[Shape]:
    """What has to be taken away from the left side wall, one after the other. The end of the back
    wall lies inside of it, and must give way a little more."""
    rings = []
    for y, foot, top, *deep in _BROKEN:
        z = np.array([foot, (foot + top) / 2, top])
        out = np.concatenate([-np.array(deep) / 1000 - deeper, np.full(3, _BEFORE)])
        rings.append(_places(np.full(6, y), np.concatenate([z, z[::-1]]), out))
    y, z = np.array(_HOLE).T
    hole = [_places(y, z, np.full(len(y), out)) for out in (-_HOLE_DEEP - deeper, _BEFORE)]
    return [lofted("Broken plaster", rings), lofted("Hole", hole)]


def _places(y: np.ndarray, z: np.ndarray, out: np.ndarray) -> np.ndarray:
    return np.column_stack([-(left.FACE.at(np.minimum(y, _CORNER), z) + out), y, z])


def wedge(site: Site, face: Face) -> Any:
    chance = np.random.default_rng(_SEED)
    given = np.array([[(y, *corner) for corner in corners] for y, *corners in _WEDGE])
    at = np.linspace(given[0, 0, 0], given[-1, 0, 0], round(np.ptp(given[:, 0, 0]) / _STEP) + 1)
    # It was put on by hand, so it goes in and out from one place to the next.
    count = given.shape[1]
    uneven = chance.normal(0, _UNEVEN, (len(at), count))
    uneven = (uneven + np.roll(uneven, 1, axis=0) + np.roll(uneven, 1, axis=1)) / np.sqrt(3)
    uneven[:, 0] = np.minimum(uneven[:, 0], 0)  # its foot lies on the wall
    rings = []
    for i, y in enumerate(at):
        z, out = (
            np.array([np.interp(y, given[:, 0, 0], given[:, j, k]) for j in range(count)])
            for k in (1, 2)
        )
        place = face.at(np.full(count, y), z)
        x = np.concatenate([place + out + uneven[i], [place[-1] + _BEHIND, place[0] + _BEHIND]])
        up = z + 0.6 * np.roll(uneven[i], 1)
        rings.append(np.column_stack([-x, np.full(len(x), y), [*up, z[-1], z[0]]]))
    thing = made(lofted("Cement", rings), Material.RED_PLASTER)
    thing.data.materials[0] = worn_plaster.kerb()
    site.add(thing, "Cement at the end of the narrow moulding", entry=159, seen="seen")
    return thing
