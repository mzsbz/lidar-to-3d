"""The pictures on which the look is judged: the film cameras, in two fixed lights.

The scan can be drawn from the same cameras, to lay it beside them.
"""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from lidar_to_3d import InputError, LidarTo3dError
from rebuild.building import Building
from rebuild.drawings import Light, Shot
from rebuild.tables import one_of
from rebuild.views import Camera

LIGHTS = (Light.AFTERNOON, Light.OVERCAST)
WARMEST, COOLEST = 2000, 10_000  # kelvin of a sun that looks like one
LARGER = 2  # how many times as wide and as high a large picture is


def shots(
    building: Building,
    out: Path,
    only: Sequence[str] = (),
    light: Light | None = None,
    kelvin: Sequence[int] = (),
) -> list[Shot]:
    """All pictures, or those of some cameras or of one light.

    With `kelvin` they are of the late afternoon alone, one for each temperature of its sun.
    """
    cameras = _cameras(building, only)
    if kelvin and light not in (None, Light.AFTERNOON):
        raise InputError("only the late afternoon has a temperature. Leave out --light or --kelvin")
    for one in kelvin:
        if not WARMEST <= one <= COOLEST:
            raise InputError(
                f"--kelvin has to be from {WARMEST} to {COOLEST} kelvin, and {one} is not"
            )
    if kelvin:
        return [
            Shot(
                camera, Light.AFTERNOON, _path(out, camera, f"{Light.AFTERNOON}-{one}K"), kelvin=one
            )
            for camera in cameras
            for one in dict.fromkeys(kelvin)
        ]
    return [
        Shot(camera, kind, _path(out, camera, kind))
        for camera in cameras
        for kind in ([light] if light else LIGHTS)
    ]


def shots_of_scan(building: Building, out: Path, only: Sequence[str] = ()) -> list[Shot]:
    """The same for the blueprint's scan, in its own colours."""
    return [
        Shot(camera, Light.NONE, _path(out, camera, "scan")) for camera in _cameras(building, only)
    ]


def large(shots: Sequence[Shot]) -> list[Shot]:
    """The same in large. They show the same, and their names say that they are large."""
    result = []
    for shot in shots:
        assert isinstance(shot.camera, Camera)
        width, height = shot.camera.size
        camera = replace(shot.camera, size=(LARGER * width, LARGER * height))
        path = shot.path.with_stem(f"{shot.path.stem}-large")
        result.append(replace(shot, camera=camera, path=path))
    return result


def _path(out: Path, camera: Camera, kind: str) -> Path:
    return out / "film" / f"{camera.name}-{kind}.png"


def _cameras(building: Building, only: Sequence[str]) -> list[Camera]:
    if not building.film:
        raise LidarTo3dError(
            f"{building.file} has no film camera. Add one as [[film]] with 'name', 'position', "
            "'target', 'lens' and 'size'"
        )
    names = [camera.name for camera in building.film]
    for name in only:
        if name not in names:
            raise InputError(f"there is no film camera '{name}'. It has to be {one_of(names)}")
    return [camera for camera in building.film if not only or camera.name in only]
