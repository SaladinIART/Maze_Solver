import random

import pytest
from oracle import cheapest, fewest_steps

from maze_solver import Grid
from maze_solver.solvers import SOLVERS

WIDTH, HEIGHT = 16, 12
START, GOAL = (0, 0), (WIDTH - 1, HEIGHT - 1)

both_modes = pytest.mark.parametrize("diagonal", [False, True], ids=["4dir", "8dir"])
every_solver = pytest.mark.parametrize("name", list(SOLVERS))
cheapest_solver = pytest.mark.parametrize("name", ["astar", "dijkstra"])


def solve(name, rows, start, goal, diagonal=False):
    """Run a solver and check everything that must hold for any solver."""
    grid = Grid.from_text("\n".join(rows))
    seen = []
    result = SOLVERS[name](grid, start, goal, diagonal=diagonal, on_expand=seen.append)
    assert result.expanded == len(seen), "on_expand must be called once per expanded cell"
    assert all(grid.is_free(cell) for cell in seen), "expanded a wall"
    assert len(set(seen)) == len(seen), "expanded a cell twice"
    if result.found:
        assert result.path[0] == start and result.path[-1] == goal
        assert len(set(result.path)) == len(result.path), "path visits a cell twice"
        assert result.cost == pytest.approx(grid.path_cost(result.path, diagonal))
    without_callback = SOLVERS[name](grid, start, goal, diagonal=diagonal)
    assert without_callback == result, "result must not depend on the callback"
    return result


def make_maps(marks, count, seed):
    """Solvable random maps. Diagonals never change what is reachable, because
    a diagonal move needs both cells beside it to be free."""
    rng = random.Random(seed)
    maps = []
    while len(maps) < count:
        rows = [
            ["#" if rng.random() < 0.3 else rng.choice(marks) for _ in range(WIDTH)]
            for _ in range(HEIGHT)
        ]
        rows[0][0] = rows[-1][-1] = "."
        rows = ["".join(row) for row in rows]
        if fewest_steps(rows, START, GOAL, False) is not None:
            maps.append(rows)
    return maps


@pytest.fixture(scope="module")
def plain_maps():
    return make_maps(".", 500, seed=1)


@pytest.fixture(scope="module")
def weighted_maps():
    return make_maps("..2359", 200, seed=2)


@every_solver
@both_modes
def test_start_equals_goal(name, diagonal):
    result = solve(name, ["..", ".."], (1, 1), (1, 1), diagonal)
    assert result.path == ((1, 1),)
    assert result.cost == 0


@every_solver
@both_modes
def test_no_path(name, diagonal):
    result = solve(name, ["..#.", "..#.", "..#."], (0, 0), (3, 2), diagonal)
    assert result.path is None and result.cost is None
    assert result.expanded == 6, "must expand everything reachable, each cell once"


@every_solver
def test_corner_gap_is_not_a_route(name):
    assert not solve(name, [".#", "#."], (0, 0), (1, 1), diagonal=True).found


@every_solver
def test_goes_around_a_corner(name):
    result = solve(name, ["..", "#."], (0, 0), (1, 1), diagonal=True)
    assert result.path == ((0, 0), (1, 0), (1, 1))


@every_solver
@pytest.mark.parametrize(
    "start, goal",
    [((1, 0), (0, 0)), ((0, 0), (1, 0)), ((0, 0), (9, 9)), ((-1, 0), (0, 0))],
    ids=["start-wall", "goal-wall", "goal-outside", "start-outside"],
)
def test_bad_endpoints(name, start, goal):
    with pytest.raises(ValueError):
        SOLVERS[name](Grid.from_text(".#."), start, goal)


@every_solver
@both_modes
def test_always_finds_a_legal_path(name, diagonal, plain_maps):
    for rows in plain_maps:
        assert solve(name, rows, START, GOAL, diagonal).found


@both_modes
@pytest.mark.parametrize("kind", ["plain_maps", "weighted_maps"])
def test_bfs_fewest_steps(diagonal, kind, request):
    for rows in request.getfixturevalue(kind):
        expected = fewest_steps(rows, START, GOAL, diagonal)
        assert solve("bfs", rows, START, GOAL, diagonal).steps == expected


@cheapest_solver
@both_modes
@pytest.mark.parametrize("kind", ["plain_maps", "weighted_maps"])
def test_cheapest_path(name, diagonal, kind, request):
    """v1.31's pixel heuristic fails this."""
    for rows in request.getfixturevalue(kind):
        expected = cheapest(rows, START, GOAL, diagonal)
        assert solve(name, rows, START, GOAL, diagonal).cost == pytest.approx(expected)


@cheapest_solver
def test_takes_the_long_way_around_slow_ground(name):
    assert solve(name, [".9.", "..."], (0, 0), (2, 0)).cost == 4


@cheapest_solver
@both_modes
def test_terrain_cheaper_than_one(name, diagonal):
    """A heuristic that assumes every cell costs at least 1 overestimates here."""
    grid = Grid(7, 2, terrain={(x, 1): 0.1 for x in range(7)})
    result = SOLVERS[name](grid, (0, 0), (6, 0), diagonal=diagonal)
    # Down, along the fast row, and back up. With diagonals, the move down cuts
    # the corner. The move up does not: a diagonal into a cost-1 cell costs more.
    expected = 2**0.5 * 0.1 + 5 * 0.1 + 1 if diagonal else 7 * 0.1 + 1
    assert result.cost == pytest.approx(expected)


@both_modes
@pytest.mark.parametrize("costs", [(1, 2, 5), (4, 6, 9), (0.2, 0.5, 3)], ids=["low", "high", "fractional"])
def test_astar_agrees_with_dijkstra_on_terrain(diagonal, costs):
    """Larger maps than the reference tests, with costs above and below 1."""
    rng = random.Random(3)
    start, goal = (0, 0), (39, 29)
    solved = 0
    for _ in range(40):
        cells = [(x, y) for x in range(40) for y in range(30)]
        walls = {c for c in cells if c not in (start, goal) and rng.random() < 0.2}
        grid = Grid(40, 30, walls, {c: rng.choice(costs) for c in cells})
        a = SOLVERS["astar"](grid, start, goal, diagonal)
        d = SOLVERS["dijkstra"](grid, start, goal, diagonal)
        assert a.found == d.found
        if a.found:
            solved += 1
            assert a.cost == pytest.approx(d.cost)
            assert a.cost == pytest.approx(grid.path_cost(a.path, diagonal))
            assert a.expanded <= d.expanded
    assert solved >= 20


def test_astar_expands_fewer_cells_than_dijkstra(plain_maps):
    total = {
        name: sum(solve(name, rows, START, GOAL).expanded for rows in plain_maps)
        for name in ("astar", "dijkstra")
    }
    assert total["astar"] < 0.9 * total["dijkstra"]
