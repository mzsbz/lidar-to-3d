"""Images on their way to the disk and back."""

from pathlib import Path

import numpy as np
import open3d as o3d
import pytest

from lidar_to_3d import LidarTo3dError, images


def photo(size: int = 512) -> np.ndarray:
    """Colours that change slowly, with a little noise. Every corner is different."""
    down, right = np.mgrid[0:size, 0:size] / size
    waves = 20 * np.sin(12 * right + 5 * down)
    image = np.stack([200 * right + waves, 200 * down + waves, 220 - 200 * right * down], axis=2)
    noise = np.random.default_rng(0).normal(size=image.shape) * 3
    return (image + noise + 20).clip(0, 255).astype(np.uint8)


def test_a_png_comes_back_as_it_was(tmp_path: Path) -> None:
    images.write(tmp_path / "colour.png", photo())

    found = images.read_png(tmp_path / "colour.png")

    assert found.dtype == np.uint8
    np.testing.assert_array_equal(found, photo())


def test_a_jpeg_looks_like_the_image(tmp_path: Path) -> None:
    images.write(tmp_path / "church.jpg", photo())

    found = np.asarray(o3d.io.read_image(tmp_path / "church.jpg"))

    assert found.shape == (512, 512, 3)
    assert np.abs(found.astype(int) - photo()).mean() < 4


def test_a_jpeg_has_the_quality_90(tmp_path: Path) -> None:
    images.write(tmp_path / "church.jpg", photo(64))

    _, brightness, _ = (tmp_path / "church.jpg").read_bytes().split(b"\xff\xdb", 2)
    # The start of the standard's table for brightness, 16 11 12 14 12 10 16 14, times 0.2.
    assert list(brightness[3:11]) == [3, 2, 2, 3, 2, 2, 3, 3]


@pytest.mark.parametrize("name", ["colour.png", "church.jpg"])
@pytest.mark.parametrize("width", [8, 64, 500, 2048])
def test_a_full_disk_is_noticed(tmp_path: Path, capfd, name: str, width: int) -> None:
    (tmp_path / name).symlink_to("/dev/full")
    noise = np.random.default_rng(0).integers(0, 256, (width, width, 3), dtype=np.uint8)

    with pytest.raises(LidarTo3dError, match=rf"{name} is incomplete.*no space is left"):
        images.write(tmp_path / name, noise)

    assert capfd.readouterr().out == ""


@pytest.mark.parametrize("name", ["colour.png", "church.jpg"])
def test_a_writer_that_wrongly_reports_success_is_noticed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    write_image = o3d.io.write_image

    def cut_short(path: Path, *arguments) -> bool:
        assert write_image(path, *arguments)
        path.write_bytes(path.read_bytes()[:-1])
        return True

    monkeypatch.setattr(o3d.io, "write_image", cut_short)

    with pytest.raises(LidarTo3dError, match=f"{name} is incomplete"):
        images.write(tmp_path / name, photo())


@pytest.mark.parametrize("share", [0, 0.5, 0.99])
def test_a_png_that_ends_early_is_refused(tmp_path: Path, capfd, share: float) -> None:
    path = tmp_path / "colour.png"
    images.write(path, photo())
    content = path.read_bytes()
    path.write_bytes(content[: int(share * len(content))])

    with pytest.raises(LidarTo3dError, match=r"colour\.png is damaged"):
        images.read_png(path)

    assert capfd.readouterr() == ("", "")


def test_a_png_that_is_missing_is_named(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match=r"colour\.png could not be read: No such file"):
        images.read_png(tmp_path / "colour.png")
