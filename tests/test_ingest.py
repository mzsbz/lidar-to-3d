import math
from pathlib import Path

import numpy as np
import open3d as o3d
import pytest
import scene

from lidar_to_3d import InputError, LidarTo3dError, StageNotBuiltError, ingest
from lidar_to_3d.ingest import ColourCloud, CropBox, WorkingCloud, check_scan

LARGE_SHIFT = (500000.25, 4100000.5, 0.0)


def write_working(work: Path, shift: tuple[float, float, float]) -> WorkingCloud:
    return WorkingCloud.write(work, scene.points(), shift)


def write_colour(work: Path, shift: tuple[float, float, float]) -> ColourCloud:
    return ColourCloud.write(work, scene.points(), scene.colours(), shift)


@pytest.mark.parametrize("write", [write_working, write_colour])
@pytest.mark.parametrize("shift", [scene.NO_SHIFT, LARGE_SHIFT, (0.1, -1 / 3, 1e-17)])
def test_positions_and_shift_survive(tmp_path: Path, write, shift) -> None:
    cloud = write(tmp_path, shift)

    np.testing.assert_array_equal(np.asarray(cloud.read().points), scene.points())
    assert cloud.shift == shift


def test_colours_survive_as_8_bit(tmp_path: Path) -> None:
    points = np.zeros((256, 3), dtype=np.float32)
    points[:, 0] = np.arange(256)
    levels = np.arange(256, dtype=np.uint8)
    colours = np.column_stack([levels, levels[::-1], np.roll(levels, 7)])

    cloud = ColourCloud.write(tmp_path, points, colours, scene.NO_SHIFT).read()

    np.testing.assert_array_equal(np.asarray(cloud.points), points)
    np.testing.assert_array_equal(np.rint(np.asarray(cloud.colors) * 255), colours)


@pytest.mark.parametrize(
    ("write", "name", "properties"),
    [
        (scene.working_cloud, "working-cloud.ply", ["float x", "float y", "float z"]),
        (
            scene.colour_cloud,
            "colour-cloud.ply",
            ["float x", "float y", "float z", "uchar red", "uchar green", "uchar blue"],
        ),
    ],
)
def test_a_cloud_is_an_ordinary_binary_ply(tmp_path: Path, write, name, properties) -> None:
    write(tmp_path)

    header = (tmp_path / name).read_bytes().split(b"end_header")[0].decode().splitlines()
    assert header == [
        "ply",
        "format binary_little_endian 1.0",
        "comment shift 0.0 0.0 0.0",
        "element vertex 651",
        *(f"property {declared}" for declared in properties),
    ]
    in_a_viewer = o3d.io.read_point_cloud(tmp_path / name)
    np.testing.assert_array_equal(np.asarray(in_a_viewer.points), scene.points())


def test_a_cloud_without_points_is_not_written(tmp_path: Path) -> None:
    nothing = np.empty((0, 3), dtype=np.float32)

    with pytest.raises(LidarTo3dError, match="no points"):
        WorkingCloud.write(tmp_path, nothing, scene.NO_SHIFT)
    with pytest.raises(LidarTo3dError, match="no points"):
        ColourCloud.write(tmp_path, nothing, nothing.astype(np.uint8), scene.NO_SHIFT)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("value", [1e300, -1e300, math.nan, math.inf])
@pytest.mark.filterwarnings("error")
def test_a_position_that_cannot_be_stored_is_not_written(tmp_path: Path, value: float) -> None:
    points = scene.points().astype(np.float64)
    points[-1, 1] = value

    with pytest.raises(LidarTo3dError, match=r"working-cloud\.ply.*not a finite number"):
        WorkingCloud.write(tmp_path, points, scene.NO_SHIFT)
    with pytest.raises(LidarTo3dError, match=r"colour-cloud\.ply.*not a finite number"):
        ColourCloud.write(tmp_path, points, scene.colours(), scene.NO_SHIFT)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("write", [scene.working_cloud, scene.colour_cloud])
def test_a_full_disk_is_reported_with_the_file(tmp_path: Path, write) -> None:
    for cloud in (WorkingCloud, ColourCloud):
        (tmp_path / cloud.NAME).symlink_to("/dev/full")

    with pytest.raises(LidarTo3dError, match=r"-cloud\.ply.*No space left on device") as failure:
        write(tmp_path)

    assert str(tmp_path) in str(failure.value)


@pytest.mark.parametrize(
    ("points", "colours"),
    [
        (np.zeros((3, 3)), np.zeros((2, 3), dtype=np.uint8)),
        (np.zeros((3, 2)), np.zeros((3, 3), dtype=np.uint8)),
        (np.zeros((3, 3)), np.zeros((3, 4), dtype=np.uint8)),
        (np.zeros((3, 3)), np.zeros((3, 3), dtype=np.float64)),
    ],
    ids=["fewer colours", "flat points", "colours with alpha", "colours as fractions"],
)
def test_arrays_that_do_not_fit_are_not_written(tmp_path: Path, points, colours) -> None:
    with pytest.raises(ValueError, match="must be"):
        ColourCloud.write(tmp_path, points, colours, scene.NO_SHIFT)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("write", [scene.working_cloud, scene.colour_cloud])
def test_a_damaged_cloud_is_refused_by_name(tmp_path: Path, write) -> None:
    cloud = write(tmp_path)
    whole = cloud.path.read_bytes()

    for damaged in (b"not a ply file", whole[:-100], whole[: whole.index(b"end_header") + 11]):
        cloud.path.write_bytes(damaged)
        with pytest.raises(LidarTo3dError, match=cloud.path.name):
            cloud.read()


@pytest.mark.parametrize("write", [scene.working_cloud, scene.colour_cloud])
@pytest.mark.parametrize("replacement", [b"", b"comment shift 1 2\n", b"comment shift a b c\n"])
def test_a_cloud_without_its_shift_is_refused(tmp_path: Path, write, replacement) -> None:
    cloud = write(tmp_path)
    content = cloud.path.read_bytes()
    cloud.path.write_bytes(content.replace(b"comment shift 0.0 0.0 0.0\n", replacement))

    with pytest.raises(LidarTo3dError, match=rf"{cloud.path.name}.*shift"):
        cloud.read()


def test_a_colour_cloud_without_colours_is_refused(tmp_path: Path) -> None:
    scene.working_cloud(tmp_path).path.rename(tmp_path / "colour-cloud.ply")

    with pytest.raises(LidarTo3dError, match=r"colour-cloud\.ply.*red green blue"):
        ColourCloud.at(tmp_path).read()


def test_a_crop_box_holds_its_corners() -> None:
    box = CropBox((-10, -10, 0), (10, 10, 5))

    assert box.minimum == (-10, -10, 0)
    assert box.maximum == (10, 10, 5)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_a_crop_box_refuses_values_that_are_not_finite(value: float) -> None:
    with pytest.raises(InputError, match="finite"):
        CropBox((0, value, 0), (1, 1, 1))
    with pytest.raises(InputError, match="finite"):
        CropBox((0, 0, 0), (1, 1, value))


@pytest.mark.parametrize("top", [2, 1])
def test_a_crop_box_refuses_a_minimum_not_below_its_maximum(top: float) -> None:
    with pytest.raises(InputError, match=r"ZMIN \(2\).*ZMAX"):
        CropBox((0, 0, 2), (1, 1, top))


def test_a_scan_is_accepted(tmp_path: Path) -> None:
    check_scan(scene.scan(tmp_path))


def test_a_scan_with_windows_line_ends_is_accepted(tmp_path: Path) -> None:
    path = scene.scan(tmp_path)
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))

    check_scan(path)


def header(*lines: str) -> bytes:
    return "\n".join(["ply", "format ascii 1.0", *lines, "end_header", "0 0 0", ""]).encode()


XYZ = ["property float x", "property float y", "property float z"]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (b"", "not a PLY"),
        (b"LASF and more", "not a PLY"),
        (b"ply\nformat ascii 2.0\nend_header\n", "header is broken.*format ascii 2.0"),
        (b"ply\nelement vertex 1\nend_header\n", "header is broken.*format"),
        (header("element vertex many", *XYZ), "header is broken.*element vertex many"),
        (header("property float x"), "header is broken.*property float x"),
        (header("elephant"), "header is broken.*elephant"),
        (b"ply\nformat ascii 1.0\nelement vertex 1\n", "header.*never ends"),
        (header("element vertex 0", *XYZ), "no points"),
        (header("element face 3", *XYZ), "no points"),
        (header("element vertex 3", *XYZ[:2]), "no points with x, y and z"),
        (header("element vertex 3", "element face 1", *XYZ), "no points with x, y and z"),
    ],
)
def test_a_file_that_is_no_usable_scan_is_refused(tmp_path: Path, content, reason) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(content)

    with pytest.raises(InputError, match=reason) as refusal:
        check_scan(path)

    assert str(path) in str(refusal.value)


NUMBER_TYPES = [
    *("char", "uchar", "short", "ushort", "int", "uint", "float", "double"),
    *("int8", "uint8", "int16", "uint16", "int32", "uint32", "float32", "float64"),
]


@pytest.mark.parametrize("kind", NUMBER_TYPES)
def test_every_number_type_is_accepted_for_positions(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(header("element vertex 1", *(f"property {kind} {axis}" for axis in "xyz")))

    check_scan(path)


@pytest.mark.parametrize("encoding", ["binary_little_endian", "binary_big_endian"])
def test_binary_scans_are_accepted(tmp_path: Path, encoding: str) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(header("element vertex 1", *XYZ).replace(b"ascii", encoding.encode()))

    check_scan(path)


def coloured(*kinds: str) -> list[str]:
    channels = ("red", "green", "blue")
    return [f"property {kind} {name}" for kind, name in zip(kinds, channels, strict=False)]


@pytest.mark.parametrize("kind", ["uchar", "uint8", "ushort", "uint16"])
def test_colours_in_8_and_16_bits_are_accepted(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(header("element vertex 1", *XYZ, *coloured(kind, kind, kind)))

    check_scan(path)


def test_a_scan_without_colours_is_accepted(tmp_path: Path) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(header("element vertex 1", *XYZ, "property float intensity"))

    check_scan(path)


@pytest.mark.parametrize(
    ("lines", "reason"),
    [
        (
            ["element camera 1", "property float focus", "element vertex 1", *XYZ],
            "points are not the first element",
        ),
        (
            ["element vertex 1", *XYZ, "property list uchar int neighbours"],
            "property 'neighbours' of its points is a list",
        ),
        (["element vertex 1", *XYZ, *coloured("uchar")], "only some of red, green and blue"),
        (
            ["element vertex 1", *XYZ, *coloured("uchar", "uchar")],
            "only some of red, green and blue",
        ),
        *(
            (["element vertex 1", *XYZ, *coloured(kind, kind, kind)], f"colours.*type {kind}")
            for kind in NUMBER_TYPES
            if kind not in ("uchar", "uint8", "ushort", "uint16")
        ),
        (["element vertex 1", *XYZ, *coloured("uchar", "float", "uchar")], "colours.*type float"),
        (["element vertex 1", *XYZ, "property real width"], "unknown type 'real'"),
        (["element vertex 1", *XYZ, "property float x"], "property 'x'.* twice"),
        (["element vertex 1", *XYZ, "element vertex 2"], "broken.*element vertex 2"),
        (["element vertex 1", *XYZ, "property float"], "broken.*property float"),
    ],
)
def test_points_and_colours_that_cannot_be_used_are_refused(
    tmp_path: Path, lines: list[str], reason: str
) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(header(*lines))

    with pytest.raises(InputError, match=reason) as refusal:
        check_scan(path)

    assert str(path) in str(refusal.value)


@pytest.mark.parametrize("faces", ["list uchar int vertex_indices", "list uchar real odd"])
def test_what_follows_the_points_does_not_matter(tmp_path: Path, faces: str) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(header("element vertex 1", *XYZ, "element face 1", f"property {faces}"))

    check_scan(path)


def test_only_the_start_of_the_file_is_searched_for_the_header(tmp_path: Path) -> None:
    path = tmp_path / "scan.ply"
    path.write_bytes(header("comment " + "x" * 1_000_000, "element vertex 1", *XYZ))

    with pytest.raises(InputError, match="never ends"):
        check_scan(path)


def test_a_missing_scan_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InputError, match=r"absent\.ply"):
        check_scan(tmp_path / "absent.ply")


def test_a_folder_is_refused_as_a_scan(tmp_path: Path) -> None:
    with pytest.raises(InputError, match=f"{tmp_path}.*folder"):
        check_scan(tmp_path)


def test_a_scan_without_read_permission_is_refused(tmp_path: Path) -> None:
    path = scene.scan(tmp_path)
    path.chmod(0)

    with pytest.raises(InputError, match="cannot be read"):
        check_scan(path)


def test_the_stage_is_not_built(tmp_path: Path) -> None:
    with pytest.raises(StageNotBuiltError):
        ingest.run(scene.scan(tmp_path), None, None, tmp_path)
