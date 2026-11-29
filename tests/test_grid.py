import math
import subprocess
import sys
from pathlib import Path

import pytest

from maze_solver import Grid, SearchResult


def test_from_text():
    grid = Grid.from_text("""
        .#3
        ..1
    """)
    assert (grid.width, grid.height) == (3, 2)
    assert grid.walls == {(1, 0)}
    assert grid.entry_cost((2, 0)) == 3
    assert grid.entry_cost((0, 0)) == 1
    assert set(grid.cells()) == {(0, 0), (2, 0), (0, 1), (1, 1), (2, 1)}


@pytest.mark.parametrize("text", ["", "..\n.", "x", "0"])
def test_bad_text(text):
    with pytest.raises(ValueError):
        Grid.from_text(text)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"width": 0, "height": 1},
        {"width": 2, "height": 2, "walls": [(2, 0)]},
        {"width": 2, "height": 2, "terrain": {(0, -1): 1}},
        {"width": 2, "height": 2, "terrain": {(0, 0): 0}},
        {"width": 2, "height": 2, "terrain": {(0, 0): math.inf}},
    ],
)
def test_bad_grid(kwargs):
    with pytest.raises(ValueError):
        Grid(**kwargs)


def test_four_direction_neighbours():
    grid = Grid.from_text("...\n.#.\n...")
    assert dict(grid.neighbours((0, 0))) == {(1, 0): 1, (0, 1): 1}
    assert dict(grid.neighbours((1, 0))) == {(0, 0): 1, (2, 0): 1}


def test_diagonal_neighbours_and_cost():
    grid = Grid.from_text("..\n.4")
    moves = dict(grid.neighbours((0, 0), diagonal=True))
    assert moves == {(1, 0): 1, (0, 1): 1, (1, 1): pytest.approx(4 * math.sqrt(2))}


@pytest.mark.parametrize("text", [".#\n..", "..\n#.", ".#\n#."])
def test_no_corner_cutting(text):
    moves = dict(Grid.from_text(text).neighbours((0, 0), diagonal=True))
    assert (1, 1) not in moves


def test_lowest_cost_ignores_walls():
    assert Grid.from_text("#35").lowest_cost == 3
    assert Grid(2, 1, walls=[(0, 0)], terrain={(0, 0): 0.5}).lowest_cost == 1


def test_path_cost():
    grid = Grid.from_text(".2\n#3")
    assert grid.path_cost([(0, 0)]) == 0
    assert grid.path_cost([(0, 0), (1, 0), (1, 1)]) == 5


@pytest.mark.parametrize("path", [[], [(0, 1)], [(0, 0), (0, 1)], [(0, 0), (1, 1)]])
def test_illegal_path(path):
    with pytest.raises(ValueError):
        Grid.from_text(".2\n#3").path_cost(path, diagonal=True)


def test_search_result():
    assert SearchResult(((0, 0), (1, 0)), 1, 2).steps == 1
    assert not SearchResult(None, None, 5).found
    with pytest.raises(ValueError):
        SearchResult(None, 3, 5)


def test_solvers_do_not_import_pygame():
    code = "import sys, maze_solver.solvers; sys.exit('pygame' in sys.modules)"
    root = Path(__file__).resolve().parent.parent
    assert subprocess.run([sys.executable, "-c", code], cwd=root).returncode == 0
