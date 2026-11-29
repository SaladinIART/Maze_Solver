import hashlib

import pytest

from maze_solver import Grid
from maze_solver.maps import (
    TERRAIN,
    Map,
    looped_maze,
    original_maze,
    random_obstacles,
    weighted_rooms,
)
from maze_solver.solvers import SOLVERS, bfs

every_maker = pytest.mark.parametrize("make", [looped_maze, random_obstacles, weighted_rooms])
SIZES = [(7, 7), (9, 15), (41, 31)]


def contents(made):
    grid = made.grid
    return (grid.width, grid.height, sorted(grid.walls), sorted(grid.terrain.items()))


def has_two_routes(made):
    """Independent of maps.py: cut each step of one route and look for another."""
    grid = made.grid
    path = bfs(grid, made.start, made.goal).path
    for cut in zip(path, path[1:]):
        seen, todo = {made.start}, [made.start]
        while todo:
            here = todo.pop()
            for there, _cost in grid.neighbours(here):
                if there not in seen and {here, there} != set(cut):
                    seen.add(there)
                    todo.append(there)
        if made.goal in seen:
            return True
    return False


@every_maker
@pytest.mark.parametrize("seed", range(5))
def test_same_seed_same_map(make, seed):
    assert contents(make(21, 15, seed)) == contents(make(21, 15, seed))


@every_maker
def test_other_seeds_other_maps(make):
    assert len({str(contents(make(21, 15, seed))) for seed in range(10)}) == 10


@every_maker
@pytest.mark.parametrize("size", SIZES)
def test_solvable_by_every_solver(make, size):
    for seed in range(10):
        made = make(*size, seed)
        assert (made.grid.width, made.grid.height) == size
        assert made.start != made.goal
        assert all(solve(made.grid, made.start, made.goal).found for solve in SOLVERS.values())


@pytest.mark.parametrize(
    "make, digest",
    [(looped_maze, "d5b33cff1a7431e0"), (random_obstacles, "1bb0dc5d6900e1b5"), (weighted_rooms, "198808e72496672f")],
)
def test_same_map_on_every_machine(make, digest):
    """Fails if a Python version or an edit changes what a seed produces."""
    assert hashlib.sha256(str(contents(make(41, 31, 7))).encode()).hexdigest()[:16] == digest


@pytest.mark.parametrize("size", [(5, 5), *SIZES])
@pytest.mark.parametrize("loops", [0, 0.1, 1])
def test_looped_maze_has_more_than_one_route(size, loops):
    for seed in range(20):
        assert has_two_routes(looped_maze(*size, seed, loops))


def test_route_check_can_tell_a_single_route():
    assert not has_two_routes(Map("corridor", Grid.from_text("..."), (0, 0), (2, 0)))


def test_more_loops_means_fewer_walls():
    counts = [len(looped_maze(41, 31, 1, loops).grid.walls) for loops in (0, 0.1, 0.5, 1)]
    assert counts == sorted(counts, reverse=True) and len(set(counts)) == 4


def test_large_looped_maze():
    """The recursive version would exceed Python's limit here."""
    made = looped_maze(151, 151, 1)
    assert bfs(made.grid, made.start, made.goal).found


def test_random_density():
    made = random_obstacles(60, 60, 1, density=0.25)
    assert 0.2 < len(made.grid.walls) / 3600 < 0.3
    assert not random_obstacles(10, 10, 1, density=0).grid.walls


def test_random_gives_up_when_unsolvable():
    with pytest.raises(ValueError, match="no solvable map"):
        random_obstacles(30, 30, 1, density=0.95)


@pytest.mark.parametrize("size", [(7, 7), (8, 9), (12, 13), (23, 17)])
def test_rooms_have_different_ground_and_are_joined(size):
    for seed in range(10):
        made = weighted_rooms(*size, seed)
        grid = made.grid
        assert grid.is_free(made.goal)
        costs = set(grid.terrain.values())
        assert len(costs) >= 4 and costs <= set(TERRAIN)
        assert all(bfs(grid, (0, 0), cell).found for cell in grid.cells())


def test_cheapest_route_differs_from_shortest_in_rooms():
    differ = 0
    for seed in range(20):
        made = weighted_rooms(35, 35, seed)
        costs = {n: SOLVERS[n](made.grid, made.start, made.goal).cost for n in ("bfs", "dijkstra")}
        differ += costs["dijkstra"] < costs["bfs"]
    assert differ >= 15


def test_original_maze():
    made = original_maze()
    assert (made.grid.width, made.grid.height) == (28, 26)
    for name in ("bfs", "astar", "dijkstra"):
        assert SOLVERS[name](made.grid, made.start, made.goal).steps == 69


@pytest.mark.parametrize(
    "make, args, kwargs",
    [
        (looped_maze, (5, 5), {"loops": -0.1}),
        (random_obstacles, (1, 1), {}),
        (random_obstacles, (-2, -2), {}),
        (random_obstacles, (5, 5), {"density": 1}),
        (weighted_rooms, (6, 7), {}),
        (weighted_rooms, (7, 7), {"room": 0}),
    ],
)
def test_bad_arguments(make, args, kwargs):
    with pytest.raises(ValueError):
        make(*args, seed=1, **kwargs)


@pytest.mark.parametrize("size", [(6, 5), (5, 6), (3, 5), (5, 3)])
def test_looped_maze_rejects_bad_sizes(size):
    with pytest.raises(ValueError, match="odd width and height"):
        looped_maze(*size, seed=1)
