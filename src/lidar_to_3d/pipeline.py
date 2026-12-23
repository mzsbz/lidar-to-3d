"""The run: every stage in order, and what is left behind."""

import os
import shutil
import sys
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import replace
from enum import StrEnum
from pathlib import Path
from tempfile import mkdtemp

from lidar_to_3d import (
    InputError,
    LidarTo3dError,
    export,
    ingest,
    interrupts,
    meshing,
    texturing,
)
from lidar_to_3d.export import Model
from lidar_to_3d.ingest import CropBox


class Stage(StrEnum):
    """The stages, in the order they run."""

    INGEST = "ingest"
    MESHING = "meshing"
    TEXTURING = "texturing"
    EXPORT = "export"


def run(
    scan: Path,
    output: Path,
    crop: CropBox | None = None,
    detail: float | None = None,
    triangles: int = meshing.DEFAULT_TRIANGLES,
    texture_size: int = texturing.DEFAULT_SIZE,
    move_to_origin: bool = False,
    keep_work: bool = False,
) -> None:
    """Turn `scan` into a model at `output`, which appears there only when it is complete."""
    ingest.check_scan(scan)
    if detail is not None:
        ingest.check_detail(detail)
    meshing.check_triangles(triangles)
    texturing.check_size(texture_size)
    _check_output(output, move_to_origin)
    export.check_blender(output)
    placed: list[Path] = []
    try:
        with _working_folder(output, keep_work) as work:
            with _stage(Stage.INGEST):
                working_cloud, colour_cloud = ingest.run(scan, crop, detail, work)
            shift = working_cloud.shift
            export.point_out_distance(output, shift, move_to_origin, working_cloud.detail)
            with _stage(Stage.MESHING):
                mesh = meshing.run(working_cloud, triangles, work)
            if colour_cloud is None:
                print(
                    f"Skipping {Stage.TEXTURING}: without colours the model will be plain grey",
                    flush=True,
                )
                surface = mesh
            else:
                with _stage(Stage.TEXTURING):
                    surface = texturing.run(mesh, colour_cloud, texture_size, work)
                    surface.check()
            with _stage(Stage.EXPORT):
                model = export.run(surface, shift, move_to_origin, work, output.name)
                model.check()
                _place(model, output, placed)
                with suppress(OSError):  # the model is in place, and its empty folder harmless
                    model.path.parent.rmdir()
        interrupts.disarm()  # the model is complete, so Ctrl-C comes too late from here on
    except KeyboardInterrupt:
        # Ctrl-C can also come after placing, while the working folder is deleted. Any
        # other failure there leaves the finished model alone.
        _remove(placed)
        raise


def _check_output(output: Path, move_to_origin: bool) -> None:
    # Whether the scan has colours does not matter: a texture only adds a file.
    model = Model(output, textured=True, move_to_origin=move_to_origin)
    files = model.files  # refuses an unknown format
    if not output.parent.is_dir():
        raise InputError(
            f"The output folder {output.parent} does not exist. Create it or choose another one."
        )
    for file in files:
        if os.path.lexists(file):
            raise InputError(f"{file} already exists. Delete it or choose another output name.")


@contextmanager
def _working_folder(output: Path, keep: bool) -> Iterator[Path]:
    """A new folder next to the output, so that a finished file is one rename away from it."""
    work = None
    obstacle = None
    try:
        try:
            with interrupts.held():  # no Ctrl-C between making the folder and knowing its name
                work = _new_folder(output)
            yield work
        finally:
            if work is None:
                pass
            elif keep:
                print(f"The working folder is kept: {work}", flush=True)
            else:
                obstacle = _delete(work)
    except KeyboardInterrupt:
        # Ctrl-C may have broken off the deletion, so finish it.
        if work is not None and not keep:
            obstacle = _delete(work)
        raise
    finally:
        # Not an error of its own: a finished model is ready, and a failure has its message.
        if obstacle is not None:
            print(f"The working folder {work} could not be deleted: {obstacle}.", file=sys.stderr)


def _new_folder(output: Path) -> Path:
    try:
        return Path(mkdtemp(dir=output.parent, prefix=f"{output.stem}-work-"))
    except OSError as error:
        raise InputError(
            f"The output folder {output.parent} cannot be written to: {error.strerror}. "
            "Choose another one."
        ) from error


def _delete(folder: Path) -> str | None:
    """Delete a folder with everything in it. Returns the system's reason if that fails."""
    try:
        shutil.rmtree(folder)
    except FileNotFoundError:
        return None
    except OSError as error:
        return error.strerror or str(error)
    return None


@contextmanager
def _stage(stage: Stage) -> Iterator[None]:
    """Announce a stage and add its name to a failure."""
    print(f"Running {stage}", flush=True)
    try:
        yield
    except LidarTo3dError as error:
        raise LidarTo3dError(f"The {stage} stage failed: {error}") from error


def _place(model: Model, output: Path, placed: list[Path]) -> None:
    """Move the files of a finished model to the output, all of them or none.

    Every file is added to `placed` before it is moved.
    """
    try:
        for file, target in zip(model.files, replace(model, path=output).files, strict=True):
            # A rename would replace a file that appeared since the check before the run.
            if os.path.lexists(target):
                raise LidarTo3dError(f"{target} already exists. No model was written.")
            placed.append(target)
            try:
                file.rename(target)
            except OSError as error:
                raise LidarTo3dError(
                    f"{target} could not be written: {error.strerror}. No model was written."
                ) from error
    except BaseException:
        _remove(placed)
        raise


def _remove(placed: list[Path]) -> None:
    while placed:
        placed[-1].unlink(missing_ok=True)
        placed.pop()
