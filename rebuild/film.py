"""The pictures on which the look is judged: the film cameras, in two fixed lights."""

from collections.abc import Sequence
from pathlib import Path

from lidar_to_3d import InputError, LidarTo3dError
from rebuild.building import Building
from rebuild.drawings import Light, Shot
from rebuild.tables import one_of

LIGHTS = (Light.AFTERNOON, Light.OVERCAST)


def shots(
    building: Building, out: Path, only: Sequence[str] = (), light: Light | None = None
) -> list[Shot]:
    """All pictures, or those of some cameras or of one light."""
    if not building.film:
        raise LidarTo3dError(
            f"{building.file} has no film camera. Add one as [[film]] with 'name', 'position', "
            "'target', 'lens' and 'size'"
        )
    names = [camera.name for camera in building.film]
    for name in only:
        if name not in names:
            raise InputError(f"there is no film camera '{name}'. It has to be {one_of(names)}")
    return [
        Shot(camera, kind, out / "film" / f"{camera.name}-{kind}.png")
        for camera in building.film
        if not only or camera.name in only
        for kind in ([light] if light else LIGHTS)
    ]
