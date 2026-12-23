"""The rasteriser that checks the product, checked against numbers worked out by hand."""

import flat
import numpy as np

# In pixels of an image of 8 x 8. The first one covers the middles below the line x + y = 4.5.
# The long side of the second one runs from (2, 8) to (8, 6.5) and passes y = 7.5 at x = 4.
CORNERS = np.array([[(0, 0), (4.5, 0), (0, 4.5)], [(8, 8), (2, 8), (8, 6.5)]])
VERTICES = np.array([(10, 20, 30), (19, 20, 30), (10, 20, 39), (0, 0, 0), (6, 0, 0), (0, 0, -3)])
TRIANGLES = np.array([(0, 1, 2), (3, 4, 5)])


def test_the_pixels_and_places_of_two_triangles() -> None:
    seen = flat.rasterise(VERTICES, TRIANGLES, CORNERS / 8, 8)

    shown = ["".join(".01"[owner + 1] for owner in row) for row in seen.owner]
    assert shown == [
        "0000....",
        "000.....",
        "00......",
        "0.......",
        "........",
        "........",
        "........",
        "....1111",
    ]
    # Two metres for each pixel, along X to the right and along Z upwards.
    np.testing.assert_allclose(seen.positions[0, 3], (17, 20, 31))
    np.testing.assert_allclose(seen.positions[2, 1], (13, 20, 35))
    # One metre for each pixel to the left, two for each downwards, from the corner (8, 8).
    np.testing.assert_allclose(seen.positions[7, 4], (3.5, 0, -1), atol=1e-12)
    np.testing.assert_allclose(seen.positions[7, 7], (0.5, 0, -1), atol=1e-12)
    assert np.isnan(seen.positions[~seen.covered]).all()
    assert (seen.covered == (seen.owner >= 0)).all()


def test_a_triangle_without_area_covers_nothing() -> None:
    corners = np.array([[(0, 0), (8, 8), (4, 4)], [(3.5, 3.5)] * 3])

    assert not flat.rasterise(VERTICES, TRIANGLES, corners / 8, 8).covered.any()


def test_patches_hang_together_through_edges_with_the_same_uvs() -> None:
    square = [(0, 1, 2), (0, 2, 3)]
    joined = [[(0, 0), (1, 0), (1, 1)], [(0, 0), (1, 1), (0, 1)]]
    cut = [[(0, 0), (1, 0), (1, 1)], [(0, 0), (0.5, 0.5), (0, 1)]]

    assert len(set(flat.patches(np.array(square), np.array(joined)))) == 1
    assert len(set(flat.patches(np.array(square), np.array(cut)))) == 2


def test_the_four_pixels_that_are_blended() -> None:
    rows, columns = flat.around(np.array([(3 / 8, 6.25 / 8), (0, 1)]), 8)

    assert set(zip(rows[0], columns[0], strict=True)) == {(5, 2), (5, 3), (6, 2), (6, 3)}
    assert set(zip(rows[1], columns[1], strict=True)) == {(7, 0)}


def test_areas() -> None:
    np.testing.assert_allclose(flat.areas(CORNERS), [4.5**2 / 2, 6 * 1.5 / 2])
    np.testing.assert_allclose(flat.areas(VERTICES[TRIANGLES]), [81 / 2, 6 * 3 / 2])
