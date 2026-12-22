"""The run: every stage in order, and what is left behind."""

import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from enum import StrEnum
from pathlib import Path
from tempfile import TemporaryDirectory

from lidar_to_3d import (
    InputError,
    LidarTo3dError,
    StageNotBuiltError,
    export,
    ingest,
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


def run(scan: Path, output: Path, crop: CropBox | None = None, keep_work: bool = False) -> None:
    """Turn `scan` into a model at `output`, which appears there only when it is complete."""
    ingest.check_scan(scan)
    _check_output(output)
    placed: list[Path] = []
    try:
        with _working_folder(output, keep_work) as work:
            with _stage(Stage.INGEST):
                working_cloud, colour_cloud = ingest.run(scan, crop, work)
            with _stage(Stage.MESHING):
                mesh = meshing.run(working_cloud, work)
            with _stage(Stage.TEXTURING):
                textured = texturing.run(mesh, colour_cloud, work)
                textured.check()
            with _stage(Stage.EXPORT):
                model = export.run(textured, work, output.name)
                model.check()
                _place(model, output, placed)
    except KeyboardInterrupt:
        # Ctrl-C can also come after placing, while the working folder is deleted. Any
        # other failure there leaves the finished model alone.
        _remove(placed)
        raise


def _check_output(output: Path) -> None:
    files = Model(output).files  # refuses an unknown format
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
    try:
        folder = TemporaryDirectory(
            dir=output.parent, prefix=f"{output.stem}-work-", delete=not keep
        )
    except OSError as error:
        raise InputError(
            f"The output folder {output.parent} cannot be written to: {error.strerror}. "
            "Choose another one."
        ) from error
    try:
        with folder as work:
            try:
                yield Path(work)
            finally:
                if keep:
                    print(f"The working folder is kept: {work}", flush=True)
    except KeyboardInterrupt:
        # Ctrl-C may have broken off the deletion, so finish it.
        if not keep:
            shutil.rmtree(folder.name, ignore_errors=True)
        raise


@contextmanager
def _stage(stage: Stage) -> Iterator[None]:
    """Announce a stage and add its name to a failure."""
    print(f"Running {stage}", flush=True)
    try:
        yield
    except StageNotBuiltError as error:
        raise LidarTo3dError(
            f"The {stage} stage is not built yet, so no model was written."
        ) from error
    except LidarTo3dError as error:
        raise LidarTo3dError(f"The {stage} stage failed: {error}") from error


def _place(model: Model, output: Path, placed: list[Path]) -> None:
    """Move the files of a finished model to the output, all of them or none.

    Every file is added to `placed` before it is moved.
    """
    try:
        for file, target in zip(model.files, Model(output).files, strict=True):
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
