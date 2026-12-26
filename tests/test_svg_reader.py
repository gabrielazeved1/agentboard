import pytest
from svg_reader import rasterize_symbol, silhouette_difference


def symbol(body, symbol_id="icon-x"):
    return f'<svg><symbol id="{symbol_id}" viewBox="0 0 16 16">{body}</symbol></svg>'


def covered(grid):
    return sum(cell for row in grid for cell in row)


def test_a_filled_rectangle_covers_the_cells_it_contains():
    grid = rasterize_symbol(symbol('<rect x="4" y="4" width="8" height="8"/>'), "icon-x")

    assert covered(grid) == 64
    assert grid[4][4] and grid[11][11]
    assert not grid[3][4] and not grid[12][11]


def test_a_filled_circle_covers_a_round_area():
    grid = rasterize_symbol(symbol('<circle cx="8" cy="8" r="6"/>'), "icon-x")

    assert grid[8][8]
    assert not grid[0][0]
    assert 90 < covered(grid) < 130


def test_a_ring_covers_only_the_edge():
    ring = '<circle cx="8" cy="8" r="6" fill="none" stroke-width="2"/>'

    grid = rasterize_symbol(symbol(ring), "icon-x")

    assert not grid[8][8]
    assert grid[8][2] and grid[2][8]
    assert 0 < covered(grid) < 80


def test_a_line_with_a_width_covers_the_cells_near_it():
    grid = rasterize_symbol(
        symbol('<line x1="2" y1="8" x2="14" y2="8" stroke-width="2"/>'), "icon-x"
    )

    assert grid[7][8] and grid[8][8]
    assert not grid[4][8] and not grid[11][8]
    assert not grid[8][0] and not grid[8][15]


def test_a_polygon_path_covers_its_inside_and_a_hole_with_evenodd_stays_empty():
    solid = rasterize_symbol(symbol('<path d="M2 2 L14 2 L14 14 L2 14 Z"/>'), "icon-x")
    hollow_path = '<path fill-rule="evenodd" d="M2 2 H14 V14 H2 Z M6 6 H10 V10 H6 Z"/>'
    hollow = rasterize_symbol(symbol(hollow_path), "icon-x")

    assert solid[8][8]
    assert not hollow[8][8]
    assert hollow[3][3]
    assert covered(hollow) == covered(solid) - 16


@pytest.mark.parametrize(
    ("body", "word"),
    [
        ('<path d="M2 2 C4 4 6 6 8 8"/>', "C"),
        ('<path d="M2 2 L4 4 A2 2 0 0 1 6 6 Z"/>', "A"),
        ('<ellipse cx="8" cy="8" rx="4" ry="2"/>', "ellipse"),
        ('<text x="2" y="8">?</text>', "text"),
    ],
)
def test_a_curve_or_an_unknown_element_is_refused_and_says_which(body, word):
    with pytest.raises(ValueError, match=word):
        rasterize_symbol(symbol(body), "icon-x")


def test_the_same_symbol_always_gives_the_same_grid():
    html = symbol(
        '<circle cx="8" cy="8" r="5"/><line x1="1" y1="1" x2="15" y2="15" stroke-width="2"/>'
    )

    assert rasterize_symbol(html, "icon-x") == rasterize_symbol(html, "icon-x")


def test_a_missing_symbol_is_an_error():
    with pytest.raises(ValueError, match="icon-y"):
        rasterize_symbol(symbol('<rect x="0" y="0" width="4" height="4"/>'), "icon-y")


def test_the_grid_has_the_asked_size():
    grid = rasterize_symbol(symbol('<rect x="0" y="0" width="16" height="16"/>'), "icon-x", size=8)

    assert len(grid) == 8
    assert all(len(row) == 8 for row in grid)
    assert covered(grid) == 64


def test_two_identical_drawings_do_not_count_as_different():
    grid = rasterize_symbol(symbol('<circle cx="8" cy="8" r="5"/>'), "icon-x")

    assert silhouette_difference(grid, grid) == 0


def test_the_same_silhouette_drawn_in_another_way_does_not_count_as_different():
    as_rect = rasterize_symbol(symbol('<rect x="2" y="2" width="6" height="6"/>'), "icon-x")
    as_path = rasterize_symbol(symbol('<path d="M2 2 H8 V8 H2 Z"/>'), "icon-x")

    assert silhouette_difference(as_rect, as_path) == 0


def test_a_different_silhouette_counts_as_different():
    square = rasterize_symbol(symbol('<rect x="2" y="2" width="12" height="12"/>'), "icon-x")
    ring = rasterize_symbol(
        symbol('<circle cx="8" cy="8" r="6" fill="none" stroke-width="2"/>'), "icon-x"
    )

    assert silhouette_difference(square, ring) > 0.2
