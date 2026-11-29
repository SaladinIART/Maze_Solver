"""Maps to solve. The same arguments and seed always give the same map."""

import random
from dataclasses import dataclass

from .grid import STRAIGHT, Cell, Grid
from .solvers import bfs

TERRAIN = (1, 2, 3, 5, 9)

ORIGINAL = """
############################
#...#...#...#.....#........#
#.#.#...#...#.....#.######.#
#.#.................######.#
#.###...######.####.#....#.#
#.#........#####...##.##.#.#
#.##################..##.###
#....................#.....#
#####.##############...#####
#####...####################
#######.####################
#.......#..#...............#
#......#........#..........#
#..........#...............#
#..........................#
#...............#..........#
###############.############
#...#...#..................#
#.#.#.......#......#.......#
#...#....#.................#
#.#.#......................#
#.#..#.....................#
#.#.#......................#
#.#........................#
#..........................#
############################
"""


@dataclass(frozen=True)
class Map:
    name: str
    grid: Grid
    start: Cell
    goal: Cell


def original_maze() -> Map:
    """The maze built into v1.31."""
    return Map("original", Grid.from_text(ORIGINAL), (1, 19), (26, 7))


def looped_maze(width: int, height: int, seed: int, loops: float = 0.1) -> Map:
    """A carved maze with some walls opened, so there is more than one route.

    `loops` is the share of the remaining inner walls to open. More are opened
    if that is not enough for a second route from start to goal.

    The carving is the recursive backtracking from the Maze_solving_runway game,
    with a list in place of recursion so that large mazes work.
    """
    if width < 5 or height < 5 or width % 2 == 0 or height % 2 == 0:
        raise ValueError("a looped maze needs an odd width and height of at least 5")
    if not 0 <= loops <= 1:
        raise ValueError("loops must be between 0 and 1")
    rng = random.Random(seed)
    start, goal = (0, 0), (width - 1, height - 1)

    # Open cells sit on even coordinates, with a wall cell between each pair.
    opened = {start}
    stack = [start]
    while stack:
        x, y = stack[-1]
        choices = [
            (dx, dy)
            for dx, dy in STRAIGHT
            if 0 <= x + 2 * dx < width
            and 0 <= y + 2 * dy < height
            and (x + 2 * dx, y + 2 * dy) not in opened
        ]
        if not choices:
            stack.pop()
            continue
        dx, dy = rng.choice(choices)
        opened |= {(x + dx, y + dy), (x + 2 * dx, y + 2 * dy)}
        stack.append((x + 2 * dx, y + 2 * dy))

    cells = [(x, y) for y in range(height) for x in range(width)]
    between = [(x, y) for x, y in cells if (x + y) % 2 == 1 and (x, y) not in opened]
    rng.shuffle(between)
    wanted = round(loops * len(between))
    for count, wall in enumerate(between):
        if count >= wanted and _has_second_route(width, height, opened, start, goal):
            break
        opened.add(wall)

    walls = [cell for cell in cells if cell not in opened]
    return Map(f"looped-{width}x{height}-{seed}", Grid(width, height, walls), start, goal)


def random_obstacles(width: int, height: int, seed: int, density: float = 0.3) -> Map:
    """Scattered walls, redrawn until the goal can be reached."""
    if width < 1 or height < 1 or width * height < 2:
        raise ValueError("start and goal need separate cells")
    if not 0 <= density < 1:
        raise ValueError("density must be at least 0 and below 1")
    rng = random.Random(seed)
    start, goal = (0, 0), (width - 1, height - 1)
    for _ in range(1000):
        walls = [
            (x, y)
            for y in range(height)
            for x in range(width)
            if rng.random() < density and (x, y) not in (start, goal)
        ]
        grid = Grid(width, height, walls)
        if bfs(grid, start, goal).found:
            return Map(f"random-{width}x{height}-{seed}", grid, start, goal)
    raise ValueError(f"no solvable map found at density {density}")


def weighted_rooms(width: int, height: int, seed: int, room: int = 5) -> Map:
    """Rooms with different ground, joined by one door per shared wall."""
    if room < 1 or width < room + 2 or height < room + 2:
        raise ValueError("there must be space for at least two rooms each way")
    rng = random.Random(seed)
    columns, rows = _spans(width, room), _spans(height, room)

    terrain: dict[Cell, float] = {}
    order: list[int] = []
    for top, bottom in rows:
        for left, right in columns:
            if not order:  # use every cost before repeating one
                order = list(TERRAIN)
                rng.shuffle(order)
            cost = order.pop()
            for y in range(top, bottom):
                for x in range(left, right):
                    terrain[x, y] = cost

    doors = set()
    for top, bottom in rows:
        for _left, right in columns[:-1]:
            doors.add((right, rng.randrange(top, bottom)))
    for _top, bottom in rows[:-1]:
        for left, right in columns:
            doors.add((rng.randrange(left, right), bottom))

    walls = [
        (x, y)
        for y in range(height)
        for x in range(width)
        if (x, y) not in terrain and (x, y) not in doors
    ]
    grid = Grid(width, height, walls, terrain)
    return Map(f"rooms-{width}x{height}-{seed}", grid, (0, 0), (width - 1, height - 1))


def _spans(length: int, room: int) -> list[tuple[int, int]]:
    """Split a length into rooms with a one-cell wall between them."""
    spans = []
    begin = 0
    while begin < length:
        end = min(begin + room, length)
        if length - end == 1:  # no space for a room after the wall
            end = length
        spans.append((begin, end))
        begin = end + 1
    return spans


def _has_second_route(
    width: int, height: int, opened: set[Cell], start: Cell, goal: Cell
) -> bool:
    """True if the goal can still be reached with some cell of one route blocked."""
    walls = {(x, y) for y in range(height) for x in range(width)} - opened
    route = bfs(Grid(width, height, walls), start, goal).path
    return any(
        bfs(Grid(width, height, walls | {cell}), start, goal).found for cell in route[1:-1]
    )
