import io
import math
import multiprocessing
import sys
from pathlib import Path

import numpy as np
import open3d as o3d
import pytest
import scans
import scene

from lidar_to_3d import InputError, LidarTo3dError, ingest, ply
from lidar_to_3d.ingest import ColourCloud, CropBox, WorkingCloud, check_scan

LARGE_SHIFT = (500000.25, 4100000.5, 0.0)


def write_working(work: Path, shift: tuple[float, float, float]) -> WorkingCloud:
    return WorkingCloud.write(work, scene.points(), shift, scene.DETAIL)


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
    ("write", "name", "comments", "properties"),
    [
        (
            scene.working_cloud,
            "working-cloud.ply",
            ["shift 0.0 0.0 0.0", "detail 0.00075"],
            ["float x", "float y", "float z"],
        ),
        (
            scene.colour_cloud,
            "colour-cloud.ply",
            ["shift 0.0 0.0 0.0"],
            ["float x", "float y", "float z", "uchar red", "uchar green", "uchar blue"],
        ),
    ],
)
def test_a_cloud_is_an_ordinary_binary_ply(
    tmp_path: Path, write, name, comments, properties
) -> None:
    write(tmp_path)

    header = (tmp_path / name).read_bytes().split(b"end_header")[0].decode().splitlines()
    assert header == [
        "ply",
        "format binary_little_endian 1.0",
        *(f"comment {comment}" for comment in comments),
        "element vertex 651",
        *(f"property {declared}" for declared in properties),
    ]
    in_a_viewer = o3d.io.read_point_cloud(tmp_path / name)
    np.testing.assert_array_equal(np.asarray(in_a_viewer.points), scene.points())


def test_a_cloud_without_points_is_not_written(tmp_path: Path) -> None:
    nothing = np.empty((0, 3), dtype=np.float32)

    with pytest.raises(LidarTo3dError, match="no points"):
        WorkingCloud.write(tmp_path, nothing, scene.NO_SHIFT, scene.DETAIL)
    with pytest.raises(LidarTo3dError, match="no points"):
        ColourCloud.write(tmp_path, nothing, nothing.astype(np.uint8), scene.NO_SHIFT)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("value", [1e300, -1e300, math.nan, math.inf])
@pytest.mark.filterwarnings("error")
def test_a_position_that_cannot_be_stored_is_not_written(tmp_path: Path, value: float) -> None:
    points = scene.points().astype(np.float64)
    points[-1, 1] = value

    with pytest.raises(LidarTo3dError, match=r"working-cloud\.ply.*not a finite number"):
        WorkingCloud.write(tmp_path, points, scene.NO_SHIFT, scene.DETAIL)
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


@pytest.mark.parametrize("detail", [0.018232475, 1 / 3, 1e-17])
def test_the_detail_survives_exactly(tmp_path: Path, detail: float) -> None:
    WorkingCloud.write(tmp_path, scene.points(), scene.NO_SHIFT, detail)

    assert WorkingCloud.at(tmp_path).detail == detail


@pytest.mark.parametrize("detail", [0, -0.5, math.nan, math.inf])
def test_a_detail_that_no_cube_can_have_is_not_written(tmp_path: Path, detail: float) -> None:
    with pytest.raises(ValueError, match="detail"):
        WorkingCloud.write(tmp_path, scene.points(), scene.NO_SHIFT, detail)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("value", [None, "", "fine", "0", "-0.5", "nan", "inf", "0.1 0.2"])
def test_a_cloud_without_a_usable_detail_is_named(tmp_path: Path, value: str | None) -> None:
    cloud = scene.working_cloud(tmp_path)
    replacement = b"" if value is None else f"comment detail {value}\n".encode()
    content = cloud.path.read_bytes()
    cloud.path.write_bytes(content.replace(b"comment detail 0.00075\n", replacement))

    with pytest.raises(LidarTo3dError, match=rf"{cloud.path}.*detail"):
        _ = cloud.detail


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


def ingested(
    work: Path, positions, colours=None, crop: CropBox | None = None, detail: float | None = None
) -> tuple[WorkingCloud, ColourCloud | None]:
    """The clouds of a scan with these points, in white unless told otherwise."""
    positions = np.array(positions, dtype=np.float64)
    colours = np.full(positions.shape, 255) if colours is None else np.array(colours)
    scans.write(work / "scan.ply", scans.columns(positions, colours))
    return ingest.run(work / "scan.ply", crop, detail, work)


def in_the_scan(cloud: WorkingCloud | ColourCloud | None) -> np.ndarray:
    """The points of a cloud at the scan's own coordinates, sorted."""
    assert cloud is not None
    points = np.asarray(cloud.read().points) + cloud.shift
    return points[np.lexsort(points.T[::-1])]


def colours_of(cloud: ColourCloud | None) -> list[list[int]]:
    assert cloud is not None
    return np.rint(np.asarray(cloud.read().colors) * 255).astype(int).tolist()


def random_points(count: int, size=(73.0, 60.0, 30.0)) -> np.ndarray:
    """Random points in a box at zero, which two of them span."""
    points = np.random.default_rng(1).uniform(0, size, (count, 3))
    points[0], points[-1] = 0, size
    return points


def test_every_encoding_gives_the_same_clouds(tmp_path: Path) -> None:
    contents = []
    for encoding in scans.ENCODINGS:
        work = tmp_path / encoding
        work.mkdir()
        colours = np.random.default_rng(2).integers(0, 256, (500, 3))
        columns = scans.columns(random_points(500), colours)
        ingest.run(scans.write(work / "scan.ply", columns, encoding), None, 0.5, work)
        contents.append([(work / cloud.NAME).read_bytes() for cloud in (WorkingCloud, ColourCloud)])

    assert contents[0] == contents[1] == contents[2]


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_normals_and_faces_change_nothing(tmp_path: Path, encoding: str) -> None:
    contents = []
    columns = scans.columns(random_points(200), np.full((200, 3), 9))
    extra = [(name, "float", np.ones(200)) for name in ("nx", "ny", "nz", "intensity")]
    for name, properties, faces in (("plain", columns, 0), ("rich", columns + extra, 50)):
        work = tmp_path / name
        work.mkdir()
        ingest.run(scans.write(work / "scan.ply", properties, encoding, faces), None, None, work)
        contents.append([(work / cloud.NAME).read_bytes() for cloud in (WorkingCloud, ColourCloud)])

    assert contents[0] == contents[1]


def test_large_coordinates_stay_exact(tmp_path: Path) -> None:
    pair = np.array([[500000.0, 4100000.0, 800.0], [500000.0012, 4100000.0004, 800.0008]])
    points = np.concatenate([pair, [[500080.0, 4100060.0, 840.0]]])

    working, colour = ingested(tmp_path, points)

    for cloud in (working, colour):
        expected = [pair.mean(axis=0), points[2]]
        np.testing.assert_allclose(in_the_scan(cloud), expected, rtol=0, atol=1e-4)


def test_16_bit_colours_are_scaled(tmp_path: Path) -> None:
    columns = scans.columns(np.zeros((1, 3)), np.array([[65535, 32896, 0]]), colour_kind="ushort")

    _, colour = ingest.run(scans.write(tmp_path / "scan.ply", columns), None, None, tmp_path)

    assert colours_of(colour) == [[255, 128, 0]]


def along_x(*values: float) -> list[tuple[float, float, float]]:
    return [(value, 0, 0) for value in values]


def test_the_default_detail_follows_the_longest_side(tmp_path: Path, capsys) -> None:
    # 73 m give cubes of 18.25 mm, and of 9.125 mm for the colours.
    points = along_x(0, 0.0091, 0.0092, 0.0182, 0.0183, 73)

    working, colour = ingested(tmp_path, points)

    expected = along_x((0 + 0.0091 + 0.0092 + 0.0182) / 4, 0.0183, 73)
    np.testing.assert_allclose(in_the_scan(working), expected, atol=1e-5)
    expected = along_x(0.0091 / 2, (0.0092 + 0.0182) / 2, 0.0183, 73)
    np.testing.assert_allclose(in_the_scan(colour), expected, atol=1e-5)
    assert "Detail: 0.0182 m" in capsys.readouterr().out


def test_a_given_detail_is_used(tmp_path: Path, capsys) -> None:
    points = along_x(0, 0.024, 0.026, 0.049, 0.051, 73)

    working, colour = ingested(tmp_path, points, detail=0.05)

    np.testing.assert_allclose(
        in_the_scan(working), along_x(0.099 / 4, 0.051, 73), rtol=0, atol=1e-5
    )
    np.testing.assert_allclose(
        in_the_scan(colour), along_x(0.012, 0.0375, 0.051, 73), rtol=0, atol=1e-5
    )
    assert "Detail: 0.05 m" in capsys.readouterr().out


def test_the_working_cloud_records_the_default_detail(tmp_path: Path) -> None:
    working, _ = ingested(tmp_path, along_x(0, 1, 125))

    assert working.detail == 0.03125


@pytest.mark.parametrize("spacing", [0.01, 1.0], ids=["dense", "coarse"])
def test_the_working_cloud_records_the_detail_given(tmp_path: Path, spacing: float) -> None:
    working, _ = ingested(tmp_path, along_x(*(np.arange(9) * spacing)), detail=0.05)

    assert working.detail == 0.05


def test_a_coarse_scan_is_kept_whole(tmp_path: Path) -> None:
    points = np.stack(np.meshgrid(*[np.arange(8.0)] * 3), axis=-1).reshape(-1, 3)

    working, colour = ingested(tmp_path, points)

    for cloud in (working, colour):
        np.testing.assert_array_equal(in_the_scan(cloud), points[np.lexsort(points.T[::-1])])


def test_the_detail_follows_the_cropped_part(tmp_path: Path, capsys) -> None:
    tower = along_x(20, 20.0015, 20.0025, 28)
    box = CropBox((19, -1, -1), (29, 1, 1))

    working, _ = ingested(tmp_path, [*along_x(0, 73), *tower], crop=box)

    np.testing.assert_allclose(in_the_scan(working), along_x(20.00075, 20.0025, 28), atol=1e-5)
    printed = capsys.readouterr().out
    assert "Detail: 0.002 m" in printed
    assert "8.00 x 0.00 x 0.00 m" in printed
    assert "Outside the box: 2 points. Used: 4." in printed


def test_points_in_one_cube_become_their_average(tmp_path: Path) -> None:
    points = along_x(1.0, 1.002, 9)
    colours = [[10, 0, 0], [20, 0, 0], [0, 0, 0]]

    working, colour = ingested(tmp_path, points, colours, detail=0.01)

    np.testing.assert_allclose(in_the_scan(working)[0], [1.001, 0, 0], atol=1e-6)
    np.testing.assert_allclose(in_the_scan(colour)[0], [1.001, 0, 0], atol=1e-6)
    assert [15, 0, 0] in colours_of(colour)


def test_a_black_point_gives_a_cube_neither_its_colour_nor_its_place(tmp_path: Path) -> None:
    # The first cube has both kinds, the one at 5 only a black point.
    points = along_x(1.0, 1.002, 5, 9)
    colours = [[0, 0, 0], [200, 100, 50], [0, 0, 0], [7, 7, 7]]

    working, colour = ingested(tmp_path, points, colours, detail=0.01)

    np.testing.assert_allclose(in_the_scan(working), along_x(1.001, 5, 9), atol=1e-6)
    np.testing.assert_allclose(in_the_scan(colour), along_x(1.002, 9), atol=1e-6)
    assert sorted(colours_of(colour)) == [[7, 7, 7], [200, 100, 50]]


def test_the_shape_does_not_depend_on_the_colours(tmp_path: Path) -> None:
    points = random_points(500)
    colours = np.random.default_rng(3).integers(0, 256, (500, 3))
    contents = []
    for black in (0, 200):
        colours[:black] = 0
        working, _ = ingested(tmp_path, points, colours, detail=5)
        contents.append(np.asarray(working.read().points))

    np.testing.assert_allclose(contents[0], contents[1], atol=1e-6)


@pytest.mark.parametrize(
    ("kind", "paint", "stored"),
    [("ushort", [1, 0, 0], [0, 0, 0]), ("uchar", [0, 0, 1], [0, 0, 1])],
)
def test_almost_black_is_a_colour(tmp_path: Path, capsys, kind: str, paint, stored) -> None:
    columns = scans.columns(np.zeros((1, 3)), np.array([paint]), colour_kind=kind)

    _, colour = ingest.run(scans.write(tmp_path / "scan.ply", columns), None, None, tmp_path)

    assert colours_of(colour) == [stored]
    assert "no colour" not in capsys.readouterr().out


@pytest.mark.parametrize("crop", [None, CropBox((-1, -1, -1), (80, 80, 80))])
def test_a_black_scan_counts_as_one_without_colours(tmp_path: Path, capsys, crop) -> None:
    points, colours = random_points(20), np.zeros((20, 3), dtype=int)
    if crop is not None:  # what lies outside it has a colour, and does not matter
        points = np.concatenate([points, points + 100])
        colours = np.concatenate([colours, colours + 9])

    working, colour = ingested(tmp_path, points, colours, crop=crop)

    assert colour is None
    assert len(in_the_scan(working)) == 20
    assert not (tmp_path / "colour-cloud.ply").exists()
    printed = capsys.readouterr().out
    assert (
        "Every point used is exactly black, so the scan counts as one without colours.\n" in printed
    )
    assert "Kept 20 points for the shape.\n" in printed


@pytest.mark.parametrize(
    ("points", "black", "remark"),
    [(1000, 47, "47 points"), (1000, 1, "1 point"), (2000, 1, None), (1000, 0, None)],
)
def test_many_points_without_a_colour_are_mentioned(
    tmp_path: Path, capsys, points: int, black: int, remark: str | None
) -> None:
    colours = np.full((points, 3), 90)
    colours[5 : 5 + black] = 0

    ingested(tmp_path, random_points(points), colours)

    printed = capsys.readouterr().out
    if remark is None:
        assert "black" not in printed
    else:
        assert (
            f"Exactly black, which counts as no colour: {remark}. Their places take the colour "
            "of the nearest point that has one.\n"
        ) in printed


def test_the_first_and_last_point_of_a_file_can_share_a_cube(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ply, "PIECE_BYTES", 2000)
    monkeypatch.setattr(ingest, "POINTS_PER_BUCKET", 50)
    points = random_points(400) + 1
    points[0], points[-1] = (0, 0, 0), (0.001, 0.001, 0.001)

    working, colour = ingested(tmp_path, points)

    for cloud in (working, colour):
        found = in_the_scan(cloud)
        assert len(found) == 399
        np.testing.assert_allclose(found[0], 0.0005, atol=1e-5)


def test_all_points_in_one_place(tmp_path: Path) -> None:
    working, colour = ingested(tmp_path, [(5.25, -3.5, 2.75)] * 10)

    for cloud in (working, colour):
        np.testing.assert_array_equal(in_the_scan(cloud), [(5.25, -3.5, 2.75)])


def test_a_point_on_a_face_of_the_box_is_used(tmp_path: Path) -> None:
    faces = [(0, 1, 1), (4, 1, 1), (1, 0, 1), (1, 4, 1), (1, 1, 0), (1, 1, 4)]
    outside = [(-0.001, 1, 1), (1, 4.001, 1), (1, 1, 9)]

    working, _ = ingested(tmp_path, faces + outside, crop=CropBox((0, 0, 0), (4, 4, 4)))

    assert in_the_scan(working).tolist() == sorted([float(v) for v in face] for face in faces)


def test_a_box_without_points_shows_the_extent(tmp_path: Path) -> None:
    points = [(-40.25, 7, 2), (32.5, -3.125, 2), (0, 0, 11), (np.nan, 900, 900)]

    with pytest.raises(LidarTo3dError, match=r"no point.*box") as failure:
        ingested(tmp_path, points, crop=CropBox((100, 100, 0), (200, 200, 10)))

    message = str(failure.value)
    for axis in ("-40.250 to 32.500 in X", "-3.125 to 7.000 in Y", "2.000 to 11.000 in Z"):
        assert axis in message


@pytest.mark.parametrize(
    ("low", "high", "shift"),
    [
        ((-40.3, -43.0, -54.3), (32.6, 29.6, -24.7), (-4, -7, -54)),
        ((500000, 4100000, 812.4), (500080, 4100060, 840), (500040, 4100030, 812)),
        # Above 16,777,216, single precision holds only every second whole number, and so on.
        ((32500001, -32500081, 5), (32500081, -32500001, 9), (32500040, -32500040, 5)),
        ((16777205, 16777206, 0), (16777225, 16777226, 9), (16777215, 16777216, 0)),
        ((99999990, 5800031, 0), (100000000, 5800031, 9), (99999992, 5800031, 0)),
    ],
    ids=["near zero", "survey", "zone number", "the last whole numbers", "steps of eight"],
)
def test_the_shift(tmp_path: Path, low, high, shift) -> None:
    working, colour = ingested(tmp_path, [low, high])

    assert colour is not None
    assert working.shift == shift
    assert colour.shift == shift
    np.testing.assert_allclose(
        np.asarray(working.read().points)[0], np.subtract(low, shift), atol=1e-5
    )


@pytest.mark.parametrize("place", [1e300, -1e300, 1e39])
def test_a_scan_too_far_away_is_explained(tmp_path: Path, place: float) -> None:
    with pytest.raises(LidarTo3dError, match="too far from zero"):
        ingested(tmp_path, [(place, 0, 0), (place, 1, 0), (place, 0, 1)])


def test_a_scan_with_intensity_only_has_no_colour_cloud(tmp_path: Path, capsys) -> None:
    columns = [*scans.columns(random_points(20)), ("intensity", "float", np.arange(20.0))]

    working, colour = ingest.run(scans.write(tmp_path / "scan.ply", columns), None, None, tmp_path)

    assert colour is None
    assert len(in_the_scan(working)) == 20
    assert not (tmp_path / "colour-cloud.ply").exists()
    printed = capsys.readouterr().out
    assert "The scan has no colours" in printed
    assert "Kept 20 points for the shape.\n" in printed


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_a_scan_cut_off_during_copying_is_refused(tmp_path: Path, encoding: str) -> None:
    whole = scans.write(tmp_path / "whole.ply", scans.columns(random_points(1000)), encoding)
    part = scans.write(tmp_path / "part.ply", scans.columns(random_points(900)), encoding)
    header, _, _ = whole.read_bytes().partition(b"end_header\n")
    _, _, points = part.read_bytes().partition(b"end_header\n")
    part.write_bytes(header + b"end_header\n" + points)

    with pytest.raises(LidarTo3dError, match="100 of 1,000 points are missing"):
        ingest.run(part, None, None, tmp_path)

    assert not (tmp_path / "working-cloud.ply").exists()


@pytest.mark.parametrize("line", ["1 2 tree 4 5 6", "1 2 3 4 5", "1 2 3 4 5 6 7", "1 2 3 300 5 6"])
@pytest.mark.parametrize("small", [False, True])
def test_a_line_that_cannot_be_read_stops_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, line: str, small: bool
) -> None:
    if small:
        monkeypatch.setattr(ply, "PIECE_BYTES", 2000)
    path = scans.write(
        tmp_path / "scan.ply", scans.columns(random_points(300), np.zeros((300, 3), dtype=int))
    )
    lines = path.read_text().splitlines()
    lines[250] = line
    lines[280] = "a later one"
    path.write_text("\n".join(lines))

    with pytest.raises(LidarTo3dError, match=f"line 251 .*'{line}'"):
        ingest.run(path, None, None, tmp_path)

    assert [file.name for file in tmp_path.iterdir()] == ["scan.ply"]


def test_invalid_points_are_skipped_and_counted(tmp_path: Path, capsys) -> None:
    points = np.arange(3000.0).reshape(1000, 3)
    points[10, 0], points[500, 1], points[999, 2] = math.nan, math.inf, -math.inf

    working, colour = ingested(tmp_path, points)

    valid = points[np.isfinite(points).all(axis=1)]
    for cloud in (working, colour):
        np.testing.assert_array_equal(in_the_scan(cloud), valid)
    printed = capsys.readouterr().out
    assert "The scan has 1,000 points." in printed
    assert "Skipped 3 points" in printed
    assert "Kept 997 points for the shape and 997 for the colours." in printed


@pytest.mark.parametrize("crop", [None, CropBox((0, 0, 0), (1, 1, 1))])
def test_a_scan_with_invalid_points_only_is_refused(tmp_path: Path, crop) -> None:
    with pytest.raises(LidarTo3dError, match="none of the 4 points"):
        ingested(tmp_path, [(math.nan, 0, 0)] * 4, crop=crop)


def test_a_detail_that_is_too_fine_is_refused_with_the_finest(tmp_path: Path) -> None:
    points = along_x(0, 73)

    with pytest.raises(LidarTo3dError, match=r"too fine.* 0\.000073 m"):
        ingested(tmp_path, points, detail=0.00001)

    working, _ = ingested(tmp_path, points, detail=0.000073)
    assert len(in_the_scan(working)) == 2


@pytest.mark.parametrize("size", [1 / 3, 7e-7, 123456.7])
def test_the_finest_detail_in_the_message_is_accepted(tmp_path: Path, size: float) -> None:
    with pytest.raises(LidarTo3dError) as failure:
        ingested(tmp_path, along_x(0, size), detail=1e-300)
    finest = str(failure.value).rstrip(".").removesuffix(" m").split()[-1]

    ingested(tmp_path, along_x(0, size), detail=float(finest))

    assert float(finest) == pytest.approx(size / 1e6, rel=0.01)


def test_a_stray_point_shows_in_the_printed_size_and_detail(tmp_path: Path, capsys) -> None:
    ingested(tmp_path, [*random_points(100), (5000, 0, 0)])

    printed = capsys.readouterr().out
    assert "The scan has 101 points. The part used is 5,000.00 x 60.00 x 30.00 m." in printed
    assert "Detail: 1.25 m" in printed


READS = ["Counting the points", "Measuring the scan", "Thinning the scan"]


def test_progress_in_a_file_is_a_line_for_every_tenth(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setattr(ply, "PIECE_BYTES", 1000)
    monkeypatch.setattr(ingest, "POINTS_PER_BUCKET", 100)

    ingested(tmp_path, random_points(1000))

    printed = capsys.readouterr().out
    assert "\r" not in printed
    for read in READS:
        lines = [line for line in printed.splitlines() if line.startswith(read)]
        assert lines == [f"{read}: {percent} %" for percent in range(10, 101, 10)]


def test_progress_in_a_terminal_stays_on_one_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setattr(ply, "PIECE_BYTES", 1000)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)

    ingested(tmp_path, random_points(1000))

    lines = capsys.readouterr().out.split("\n")
    for read in READS:
        (line,) = (line for line in lines if read in line)
        steps = line.split("\r")
        assert steps[-1] == f"{read}: 100 %"
        assert len(steps) > 11


def test_a_failure_in_a_terminal_starts_on_a_line_of_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setattr(ply, "PIECE_BYTES", 1000)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    path = scans.write(tmp_path / "scan.ply", scans.columns(random_points(1000)))
    path.write_text(path.read_text().removesuffix("\n") + "x\n")

    with pytest.raises(LidarTo3dError, match="line 1007"):
        ingest.run(path, None, None, tmp_path)

    printed = capsys.readouterr().out
    assert "Measuring" in printed.splitlines()[-1]
    assert printed.endswith("\n")


def fail_to_open(monkeypatch: pytest.MonkeyPatch, chosen, substitute) -> None:
    """Open something else instead of the files that `chosen` picks by path and mode."""
    path_open = Path.open

    def opened(self: Path, mode: str = "r", *args, **kwargs):
        if chosen(self, mode):
            return substitute(self)
        return path_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", opened)


def test_a_full_disk_while_thinning(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fail_to_open(
        monkeypatch,
        lambda path, mode: "w" in mode and path.parent != tmp_path,
        lambda _: open("/dev/full", "wb"),  # noqa: SIM115
    )
    path = scene.scan(tmp_path)

    with pytest.raises(LidarTo3dError, match=f"{tmp_path}/.*No space left on device"):
        ingest.run(path, None, None, tmp_path)

    assert [file.name for file in tmp_path.iterdir()] == ["scan.ply"]


def test_a_scan_that_cannot_be_read_any_more(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Broken(io.BytesIO):
        """A file on a disk that fails after the header."""

        def read(self, *_) -> bytes:
            if self.tell() > 0:
                raise OSError(5, "Input/output error")
            return super().read()

    path = scene.scan(tmp_path)
    content = path.read_bytes()
    fail_to_open(monkeypatch, lambda opened, mode: opened == path, lambda _: Broken(content))

    with pytest.raises(LidarTo3dError, match=r"scan\.ply .*Input/output error"):
        ingest.run(path, None, None, tmp_path)


def test_a_scan_that_disappears_is_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = scene.scan(tmp_path)
    header = check_scan(path)
    monkeypatch.setattr(ingest, "check_scan", lambda _: header)
    path.unlink()

    with pytest.raises(LidarTo3dError, match=r"scan\.ply .*No such file"):
        ingest.run(path, None, None, tmp_path)


@pytest.mark.parametrize("small", [False, True])
def test_only_the_clouds_stay_in_the_working_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, small: bool
) -> None:
    if small:
        monkeypatch.setattr(ply, "PIECE_BYTES", 2000)
    work = tmp_path / "work"
    work.mkdir()

    clouds = ingest.run(scene.scan(tmp_path), None, None, work)

    assert clouds == (WorkingCloud.at(work), ColourCloud.at(work))
    assert {file.name for file in work.iterdir()} == {"working-cloud.ply", "colour-cloud.ply"}
    assert multiprocessing.active_children() == []
