"""Reading the points of a scan, whole and in pieces that are far too small."""

from pathlib import Path

import numpy as np
import pytest
import scans

from lidar_to_3d import LidarTo3dError, ply

COUNT = 60
HEADER_LINES = 10  # of the scan in `damaged`


@pytest.fixture(params=["one piece", "small pieces"], autouse=True)
def small_pieces(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> bool:
    small = request.param == "small pieces"
    if small:
        monkeypatch.setattr(ply, "PIECE_BYTES", 200)
    return small


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "scan.ply"


def positions() -> np.ndarray:
    """Values that single precision could not hold."""
    return np.random.default_rng(1).uniform(-5e6, 5e6, (COUNT, 3))


def colours(limit: int = 255) -> np.ndarray:
    return np.random.default_rng(2).integers(0, limit, (COUNT, 3), endpoint=True)


def read(path: Path) -> tuple[np.ndarray, np.ndarray | None]:
    header = ply.read_header(path)
    spans = ply.cut(path, header)
    counts = [ply.count(path, header, span) for span in spans]
    parts = [ply.read(path, header, piece) for piece in ply.pieces(path, header, spans, counts)]
    found = [colours for _, colours in parts if colours is not None]
    assert len(found) in (0, len(parts))
    return np.concatenate([part for part, _ in parts]), np.concatenate(found) if found else None


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
@pytest.mark.parametrize("faces", [0, 40])
def test_the_same_points_come_back_from_every_encoding(
    path: Path, encoding: str, faces: int, small_pieces: bool
) -> None:
    scans.write(path, scans.columns(positions(), colours()), encoding, faces)

    found, found_colours = read(path)

    np.testing.assert_array_equal(found, positions())
    np.testing.assert_array_equal(found_colours, colours())
    assert found.dtype == np.float64
    header = ply.read_header(path)
    assert (len(ply.cut(path, header)) > 3) == small_pieces


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_other_properties_are_ignored(path: Path, encoding: str) -> None:
    extra = np.random.default_rng(3).uniform(-1, 1, COUNT)
    x, y, z, red, green, blue = scans.columns(positions(), colours())
    first, between, last = ((name, "float", extra) for name in ("nx", "intensity", "time"))
    scans.write(path, [first, blue, x, between, z, red, y, green, last], encoding)

    found, found_colours = read(path)

    np.testing.assert_array_equal(found, positions())
    np.testing.assert_array_equal(found_colours, colours())


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_a_scan_without_colours_has_none(path: Path, encoding: str) -> None:
    scans.write(path, scans.columns(positions()), encoding)

    found, found_colours = read(path)

    np.testing.assert_array_equal(found, positions())
    assert found_colours is None


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
@pytest.mark.parametrize("kind", ["int", "float"])
def test_positions_in_other_number_types(path: Path, encoding: str, kind: str) -> None:
    expected = np.rint(positions()).astype(scans.NUMBERS[kind])
    scans.write(path, scans.columns(expected, kind=kind), encoding)

    np.testing.assert_array_equal(read(path)[0], expected)


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_16_bit_colours_keep_their_unit(path: Path, encoding: str) -> None:
    expected = colours(65535)
    scans.write(path, scans.columns(positions(), expected, colour_kind="ushort"), encoding)

    np.testing.assert_array_equal(read(path)[1], expected)


@pytest.mark.parametrize(
    ("old", "new"),
    [(b"\n", b"\r\n"), (b" ", b"\t"), (b" ", b"  "), (b"\n", b" \n")],
    ids=["windows line ends", "tabs", "double spaces", "spaces at the end"],
)
def test_other_spacing_changes_nothing(path: Path, old: bytes, new: bytes) -> None:
    scans.write(path, scans.columns(positions(), colours()))
    path.write_bytes(path.read_bytes().replace(old, new))

    found, found_colours = read(path)

    np.testing.assert_array_equal(found, positions())
    np.testing.assert_array_equal(found_colours, colours())


def test_the_last_line_may_lack_its_end(path: Path) -> None:
    scans.write(path, scans.columns(positions(), colours()))
    path.write_bytes(path.read_bytes().removesuffix(b"\n"))

    np.testing.assert_array_equal(read(path)[0], positions())


@pytest.mark.parametrize("word", ["1e400", "+5", "-0.0", ".5", "5.", "1E3", "NaN", "Infinity"])
def test_other_ways_to_write_a_number(path: Path, word: str) -> None:
    damage(path, {7: f"1 2 {word} 4 5 6"})

    np.testing.assert_array_equal(read(path)[0][7], [1, 2, float(word)])


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_values_that_are_no_finite_number_are_read(path: Path, encoding: str) -> None:
    expected = positions()
    expected[3] = [np.nan, np.inf, -np.inf]
    scans.write(path, scans.columns(expected, colours()), encoding)

    np.testing.assert_array_equal(read(path)[0], expected)


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_missing_points_are_counted(path: Path, encoding: str) -> None:
    scans.write(path, scans.columns(positions(), colours()), encoding)
    content = path.read_bytes()
    if encoding == "ascii":
        path.write_bytes(b"".join(content.splitlines(keepends=True)[:-3]))
    else:  # 27 bytes per point: two points and a bit are gone
        path.write_bytes(content[: -2 * 27 - 5])

    with pytest.raises(LidarTo3dError, match=r"scan\.ply.* 3 of 60 points are missing"):
        read(path)


@pytest.mark.parametrize("encoding", scans.ENCODINGS)
def test_a_file_that_ends_after_its_header(path: Path, encoding: str) -> None:
    scans.write(path, scans.columns(positions(), colours()), encoding)
    content = path.read_bytes()
    path.write_bytes(content[: content.index(b"end_header\n") + 11])

    with pytest.raises(LidarTo3dError, match="60 of 60 points are missing"):
        read(path)


def damage(path: Path, lines: dict[int, str]) -> None:
    """Write a good scan with some of its points, counted from 0, replaced by these lines."""
    scans.write(path, scans.columns(positions(), colours()))
    content = path.read_text().split("\n")
    assert content[HEADER_LINES - 1] == "end_header"
    for point, line in lines.items():
        content[HEADER_LINES + point] = line
    path.write_text("\n".join(content))


@pytest.mark.parametrize("point", [0, 31, COUNT - 1])
@pytest.mark.parametrize(
    ("line", "reason"),
    [
        ("", "0 values instead of 6"),
        ("1 2 abc 4 5 6", "'abc' is not a number"),
        ("1 2 0x10 4 5 6", "'0x10' is not a number"),
        ("1 2 1_0 4 5 6", "'1_0' is not a number"),
        ('1 2 "3" 4 5 6', "'\"3\"' is not a number"),
        ("1,5 2 3 4 5 6", "'1,5' is not a number"),
        ("1 2 3 4 5", "5 values instead of 6"),
        ("1 2 3 4 5 6 7", "7 values instead of 6"),
        ("1 2 3 4 5 6 # note", "8 values instead of 6"),
        ("# 2 3 4 5 6", "'#' is not a number"),
        ("1 2 3 300 5 6", "colour.*0 to 255"),
        ("1 2 3 4 -1 6", "colour.*0 to 255"),
        ("1 2 3 4 5 12.5", "colour.*0 to 255"),
        ("1 2 3 4 5 nan", "colour.*0 to 255"),
    ],
)
def test_a_line_that_cannot_be_read_is_shown_with_its_number(
    path: Path, point: int, line: str, reason: str
) -> None:
    damage(path, {point: line})

    with pytest.raises(LidarTo3dError, match=reason) as failure:
        read(path)

    assert f"line {HEADER_LINES + point + 1} " in str(failure.value)
    assert f"'{line}'" in str(failure.value)
    assert str(path) in str(failure.value)


def test_a_short_line_before_a_long_one_is_not_made_up_for(path: Path) -> None:
    damage(path, {20: "1 2 3 4 5", 21: "1 2 3 4 5 6 7"})

    with pytest.raises(LidarTo3dError, match=f"line {HEADER_LINES + 21} .*5 values instead of 6"):
        read(path)


def test_a_long_line_is_shown_shortened(path: Path) -> None:
    damage(path, {5: "7" * 1000})

    with pytest.raises(LidarTo3dError, match=r"'7{80}…'"):
        read(path)


def test_a_colour_too_large_for_16_bits(path: Path) -> None:
    scans.write(path, scans.columns(positions(), colours(), colour_kind="ushort"))
    content = path.read_text().removesuffix("\n").rsplit(" ", 1)[0]
    path.write_text(f"{content} 65536\n")

    with pytest.raises(LidarTo3dError, match=r"line 70 .*0 to 65535"):
        read(path)


def test_a_damaged_line_after_the_points_does_not_matter(path: Path) -> None:
    scans.write(path, scans.columns(positions()), faces=20)
    path.write_bytes(path.read_bytes() + b"neither a point nor a face\n")

    np.testing.assert_array_equal(read(path)[0], positions())
