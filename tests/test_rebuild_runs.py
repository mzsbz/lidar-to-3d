"""What runs along the walls of the church, from the tables that the scan gave. No Blender."""

import numpy as np
import pytest

from lidar_to_3d import LidarTo3dError
from rebuild.church.kit.runs import (
    Edge,
    Run,
    block,
    bodies,
    pier,
    pier_behind,
    places,
    starts,
    turned,
)
from rebuild.views import Side

# A step and a slanted lip, whose lip is 20 mm further out and 10 mm higher at y 4 than at y 0.
RUN = Run(
    pieces=(((1000, 500), (1100, 500)), ((1100, 600), (1150, 650)), ((1200, 700),)),
    rows=(
        (0.0, 1000, 500, 1100, 600, 1200, 700),
        (4.0, 1000, 500, 1100, 600, 1220, 710),
    ),
)
BACK = Run(
    pieces=(((8000, 500), (8080, 510)), ((8100, 600),), ((8150, 700),)),
    rows=((-1.0, 8000, 500, 8100, 600, 8150, 700), (1.0, 8000, 500, 8100, 600, 8150, 700)),
)
TOP, FOOT = ((100, 10), (300, 10)), ((100, 0),)
# A top that is 300 mm wide at y 1 and 340 mm at y 3, and 20 mm lower there.
UNEVEN = Run(
    pieces=(((60, 10), (200, 8)), ((300, 0),), ((300, -400),)),
    rows=((1.0, 60, 10, 300, 0, 300, -400), (3.0, 60, -10, 340, -20, 330, -400)),
)


def test_a_section_goes_through_its_corners() -> None:
    sections = RUN.sections([0.0, 2.0, 4.0])

    assert sections.shape == (3, 5, 2)
    assert sections[0] == pytest.approx(
        np.array([(1.0, 0.5), (1.1, 0.5), (1.1, 0.6), (1.15, 0.65), (1.2, 0.7)])
    )
    assert sections[1, -1] == pytest.approx((1.21, 0.705))  # half the way
    assert sections[2, 3] == pytest.approx((1.16, 0.655))  # in the middle of a stretched piece


def test_a_run_ends_as_it_is_at_its_last_place() -> None:
    assert RUN.sections([-3.0, 9.0])[:, -1] == pytest.approx(np.array([(1.2, 0.7), (1.22, 0.71)]))


def test_the_places_of_a_body_are_those_of_the_table_and_more_between_them() -> None:
    assert places(RUN, -1.0, 5.0, every=2.0) == pytest.approx([-1, 0, 2, 4, 5])
    assert places(RUN, 5.0, -1.0, every=2.0) == pytest.approx([5, 4, 2, 0, -1])
    assert places(RUN, 1.0, 3.0, every=9.0) == pytest.approx([1, 3])
    also = [row[0] for row in UNEVEN.rows]
    assert places(RUN, -1.0, 5.0, every=9.0, also=also) == pytest.approx([-1, 0, 1, 3, 4, 5])


@pytest.mark.parametrize(("side", "outwards"), [(Side.LEFT, -1), (Side.RIGHT, 1)])
def test_a_body_lies_on_its_side_of_the_church(side: Side, outwards: int) -> None:
    (shape,) = bodies("Lip", [Edge(side, RUN, TOP, FOOT)], [[0.0, 2.0, 4.0]])

    assert shape.is_closed
    assert shape.volume > 0
    x, y, z = shape.vertices.T
    assert (x * outwards).max() == pytest.approx(1.22)
    assert (x * outwards).min() == pytest.approx(0.9)
    assert (y.min(), y.max()) == pytest.approx((0, 4))
    assert (z.min(), z.max()) == pytest.approx((0.5, 0.72))


def test_a_top_can_be_as_uneven_as_its_wall() -> None:
    edge = Edge(Side.LEFT, RUN, UNEVEN, FOOT)

    (shape,) = bodies("Lip", [edge], [[1.0, 3.0]])

    *_, top, foot, count = starts([edge])
    assert (top, foot, count) == (5, 9, 10)
    first, last = shape.vertices.reshape(2, count, 3)
    first, last = (first, last) if first[0, 1] < last[0, 1] else (last, first)
    # The lip is at 1205 and 702.5 mm at y 1, and at 1215 and 707.5 mm at y 3.
    assert first[top + 2] == pytest.approx((-0.905, 1, 0.7025))
    assert last[top + 2] == pytest.approx((-0.875, 3, 0.6875))
    assert last[top + 3] == pytest.approx((-0.885, 3, 0.3075))


def test_two_sides_meet_in_a_mitre() -> None:
    edges = [Edge(Side.RIGHT, RUN, TOP, FOOT), Edge(Side.BACK, BACK, TOP, FOOT)]

    side, back = bodies("Lip", edges, [[0.0, 4.0, 8.0], [1.2, 0.0, -1.0]])

    for shape in (side, back):
        assert shape.is_closed
        assert shape.volume > 0
    corner = side.vertices[side.vertices[:, 1].argmax()]
    assert corner == pytest.approx((1.22, 8.15, 0.705), abs=0.02)
    # Both have the same corners where they meet.
    shared = {tuple(v) for v in side.vertices.round(6)} & {tuple(v) for v in back.vertices.round(6)}
    around = len(shared)
    assert around >= 5 + len(TOP) + len(FOOT)
    # A place beside the mitre has its section, and one beyond it has none.
    assert len(side.vertices) == len(back.vertices) == 4 * around
    (short, _) = bodies("Lip", edges, [[0.0, 4.0, 8.3], [1.2, 0.0, -1.0]])
    assert len(short.vertices) == 3 * around


def test_a_run_keeps_its_bend_beside_a_mitre() -> None:
    """The top of the cover reaches 60 cm inwards, and the run begins to rise 40 cm before."""
    level = (((1000, 0),), ((1100, 100),))
    side = Run(level, ((0.0, 1000, 0, 1100, 100),))
    rising = Run(
        (((5000, 0),), ((5100, 100),)),
        ((-1.0, 5000, 200, 5100, 300), (0.6, 5000, 0, 5100, 100), (2.0, 5000, 0, 5100, 100)),
    )
    edges = [Edge(Side.RIGHT, side, ((600, 0),)), Edge(Side.BACK, rising, ((600, 0),))]

    first, second = bodies("Cover", edges, [[0.0, 6.0], [2.0, 0.6, 0.5, -1.0]])

    for shape in (first, second):
        assert shape.is_closed
        assert shape.volume > 0
    x, y, z = second.vertices.T
    lip = np.isclose(y, 5.1, atol=1e-6)
    assert sorted(x[lip]) == pytest.approx([-1.0, 0.5, 0.6, 1.1])
    assert z[lip][np.argsort(x[lip])] == pytest.approx([0.3, 0.1125, 0.1, 0.1])
    # The inner edge lies 4.5 m from the front, and there the mitre is at 0.5.
    inner = np.isclose(y, 4.5, atol=1e-6)
    assert x[inner].max() == pytest.approx(0.5)


def test_the_end_of_a_rising_run_turns_into_the_wall() -> None:
    """The moulding of a gable's side ends on a wall that goes on beside it."""
    rising = Run(
        (((5000, 0),), ((5050, 20),), ((5100, 100),)),
        ((1.0, 5000, 400, 5050, 420, 5100, 500), (5.0, 5000, 0, 5050, 20, 5100, 100)),
    )
    edge = Edge(Side.BACK, rising, ((300, 10),), ((300, 0),))
    (shape,) = bodies("Lip", [edge], [[4.0, 3.0, 2.0]])
    count = 5

    first, second = turned(shape, count, Side.BACK, corner=2.1, wall=5.0, depth=4.7)

    for body in (first, second):
        assert body.is_closed
        assert body.volume > 0
    # Only the last section moved. What stands out of the wall goes on as far beyond the corner.
    assert first.vertices[:-count] == pytest.approx(shape.vertices[:-count])
    end = first.vertices[-count:]
    assert end[:3] == pytest.approx(
        np.array([(2.1, 5.0, 0.29), (2.05, 5.05, 0.315), (2, 5.1, 0.4)])
    )
    # From there on each point goes straight into the wall.
    into = second.vertices.reshape(2, count, 3)
    assert {tuple(p) for p in end.round(6)} in [{tuple(p) for p in r.round(6)} for r in into]
    assert into[:, :, 1].min(axis=1).min() == pytest.approx(4.7)
    assert np.ptp(into[:, :, [0, 2]], axis=0) == pytest.approx(0)


def test_a_side_without_room_for_its_mitres_is_refused() -> None:
    edges = [Edge(Side.RIGHT, RUN), Edge(Side.BACK, BACK), Edge(Side.LEFT, RUN)]
    narrow = [Edge(e.side, e.run, ((1300, 0),)) for e in edges]

    with pytest.raises(LidarTo3dError, match=r"'Lip' is too short for its mitres"):
        bodies("Lip", narrow, [[0.0, 9.0], [2.0, 0.9, -0.9, -2.0], [9.0, 0.0]])


def test_two_parts_of_a_run_meet_where_it_is_cut() -> None:
    lower, upper = RUN.part(0, 1), RUN.part(1, 2)

    assert lower.sections([4.0])[0] == pytest.approx(RUN.sections([4.0])[0, :3])
    assert upper.sections([4.0])[0] == pytest.approx(RUN.sections([4.0])[0, 2:])


def test_where_the_corners_of_two_sides_stand_in_their_common_outline() -> None:
    edges = [Edge(Side.RIGHT, RUN, TOP, FOOT), Edge(Side.BACK, BACK, TOP, FOOT)]

    # Both have a point between their first two corners, not at the same place, and only the first
    # one has one between the next two.
    first, second, lip, top, foot, count = starts(edges)

    assert (first, second, lip) == (0, 3, 5)
    assert (top, foot, count) == (6, 8, 9)
    section = bodies("Lip", edges, [[0.0, 4.0], [1.2, -1.0]])[0].vertices[:count]
    assert set(section[:, 1]) == {0.0}
    assert section[second][[0, 2]] == pytest.approx((1.1, 0.6))
    assert section[lip][[0, 2]] == pytest.approx((1.2, 0.7))


def test_a_pier_stands_out_of_its_wall_and_wears_its_moulding() -> None:
    edge = Edge(Side.LEFT, RUN, TOP, ((100, -200), (10, -200)))

    shape = pier("Pier", edge, 1.0, 1.4, proud=70)

    assert shape.is_closed
    assert shape.volume > 0
    x, y, z = shape.vertices.T
    assert z.min() == pytest.approx(0.3)
    foot = np.isclose(z, 0.3)
    assert x[foot].min() == pytest.approx(-1.06)  # 990 of the wall and 70
    assert (y[foot].min(), y[foot].max()) == pytest.approx((1.0, 1.4))
    # The lip is 206 mm further out than the wall at y 1.2, so also on both sides of the pier.
    assert x.min() == pytest.approx(-1.276)
    assert (y.min(), y.max()) == pytest.approx((0.794, 1.606))
    assert 0.703 < z.max() < 0.71  # over the top of the wall, so that no two faces lie in one


def test_a_pier_stands_out_of_the_inner_side_of_its_wall_too() -> None:
    edge = Edge(Side.RIGHT, RUN, TOP, FOOT)

    shape = pier_behind("Pier", edge, 1.8, 2.2, inwards=(390, 350), down=(100, 900))

    assert shape.is_closed
    x, y, z = shape.vertices.T
    # The lip is at 1210 and 705 mm.
    assert (z.min(), z.max()) == pytest.approx((-0.195, 0.605))
    assert (x[z > 0].min(), x[z < 0].min()) == pytest.approx((0.82, 0.86))
    assert x.max() == pytest.approx(1.01)
    assert (y.min(), y.max()) == pytest.approx((1.8, 2.2))


def test_a_block_grows_by_its_moulding_on_all_sides() -> None:
    shape = block("Block", (1.0, 2.0, 1.5, 2.6), ((0, 500), (0, 900), (40, 950)))

    assert shape.is_closed
    assert shape.volume > 0
    assert shape.vertices.min(axis=0) == pytest.approx((0.96, 1.96, 0.5))
    assert shape.vertices.max(axis=0) == pytest.approx((1.54, 2.64, 0.95))


@pytest.mark.parametrize("sign", [1, -1])
def test_a_block_between_two_low_walls_has_a_hollow_corner_towards_the_roof(sign: int) -> None:
    x0, x1 = sorted((sign * 1.0, sign * 1.5))
    plan = (x0, 2.0, x1, 2.6)
    shape = block("Block", plan, ((0, 500), (40, 950)), hollow=(sign * 1.2, 2.3))

    assert shape.is_closed
    area = 0.5 * 0.6 - 0.2 * 0.3, 0.54 * 0.68 - 0.2 * 0.34
    middle = 0.52 * 0.64 - 0.2 * 0.32
    assert shape.volume == pytest.approx((area[0] + 4 * middle + area[1]) * 0.45 / 6, rel=1e-3)
    top = shape.vertices[shape.vertices[:, 2] > 0.9]
    # Not wider towards the middle, where the wall at the back goes on.
    assert (sign * top[:, 0]).min() == pytest.approx(1.0)
    assert (sign * top[:, 0]).max() == pytest.approx(1.54)
    assert (top[:, 1].min(), top[:, 1].max()) == pytest.approx((1.96, 2.64))
    corner = np.isclose(top[:, 0], sign * 1.2) & np.isclose(top[:, 1], 2.3)
    assert corner.sum() == 1


def test_rows_that_do_not_fit_the_pieces_are_refused() -> None:
    with pytest.raises(LidarTo3dError, match="3 pieces, but a row of 5 numbers"):
        Run(pieces=RUN.pieces, rows=((0.0, 1000, 500, 1100, 600),))


def test_sides_with_other_corners_are_refused() -> None:
    other = Run(pieces=(((0, 0),), ((1, 1),)), rows=((0.0, 0, 0, 1, 1),))

    with pytest.raises(LidarTo3dError, match=r"'Lip'.*as many corners"):
        bodies("Lip", [Edge(Side.RIGHT, RUN), Edge(Side.BACK, other)], [[0, 1], [1, 0]])
