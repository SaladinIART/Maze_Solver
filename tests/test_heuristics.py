import math

import pytest
from oracle import cheapest

from maze_solver.heuristics import manhattan, octile


def test_manhattan_is_in_cells():
    """Regression for v1.31, which used pixels (20 per cell)."""
    assert manhattan((0, 0), (1, 0)) == 1
    assert manhattan((2, 7), (5, 3)) == 7
    assert manhattan((5, 3), (2, 7)) == 7
    assert manhattan((4, 4), (4, 4)) == 0


def test_octile():
    assert octile((0, 0), (3, 0)) == pytest.approx(3)
    assert octile((0, 0), (3, 3)) == pytest.approx(3 * math.sqrt(2))
    assert octile((5, 1), (0, 3)) == pytest.approx(3 + 2 * math.sqrt(2))
    assert octile((4, 4), (4, 4)) == 0


@pytest.mark.parametrize(
    "heuristic, diagonal", [(manhattan, False), (octile, True)], ids=["manhattan", "octile"]
)
def test_exact_on_an_open_grid(heuristic, diagonal):
    rows = ["......"] * 5
    for goal in [(x, y) for x in range(6) for y in range(5)]:
        assert heuristic((1, 2), goal) == pytest.approx(cheapest(rows, (1, 2), goal, diagonal))
