"""The map. Positions are (x, y) cells, never pixels."""

import math
from collections.abc import Iterable, Iterator, Mapping

Cell = tuple[int, int]

STRAIGHT = ((0, 1), (0, -1), (1, 0), (-1, 0))
DIAGONAL = ((1, 1), (1, -1), (-1, 1), (-1, -1))


class Grid:
    """A rectangle of cells, some of them walls, some of them slow to enter."""

    def __init__(
        self,
        width: int,
        height: int,
        walls: Iterable[Cell] = (),
        terrain: Mapping[Cell, float] | None = None,
    ):
        """`terrain` maps a cell to the cost of entering it. The default is 1."""
        if width < 1 or height < 1:
            raise ValueError("a grid needs at least one cell")
        self.width = width
        self.height = height
        self.walls = frozenset(walls)
        self.terrain = dict(terrain or {})
        for cell in self.walls | self.terrain.keys():
            if not self.in_bounds(cell):
                raise ValueError(f"{cell} is outside the grid")
        for cell, cost in self.terrain.items():
            if not (math.isfinite(cost) and cost > 0):
                raise ValueError(f"terrain cost at {cell} must be positive, got {cost}")

    @classmethod
    def from_text(cls, text: str) -> "Grid":
        """Read a map: `#` is a wall, `.` costs 1, digits 1-9 cost that much."""
        rows = text.split()
        if not rows or any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("all rows must have the same length")
        walls, terrain = set(), {}
        for y, row in enumerate(rows):
            for x, mark in enumerate(row):
                if mark == "#":
                    walls.add((x, y))
                elif mark in "123456789":
                    terrain[x, y] = int(mark)
                elif mark != ".":
                    raise ValueError(f"unknown mark {mark!r}")
        return cls(len(rows[0]), len(rows), walls, terrain)

    def in_bounds(self, cell: Cell) -> bool:
        return 0 <= cell[0] < self.width and 0 <= cell[1] < self.height

    def is_free(self, cell: Cell) -> bool:
        return self.in_bounds(cell) and cell not in self.walls

    def cells(self) -> Iterator[Cell]:
        """Every free cell."""
        for y in range(self.height):
            for x in range(self.width):
                if (x, y) not in self.walls:
                    yield x, y

    def entry_cost(self, cell: Cell) -> float:
        return self.terrain.get(cell, 1)

    @property
    def lowest_cost(self) -> float:
        """Cheapest cost of entering any free cell."""
        return min((self.entry_cost(cell) for cell in self.cells()), default=1)

    def neighbours(self, cell: Cell, diagonal: bool = False) -> Iterator[tuple[Cell, float]]:
        """Yield (next cell, cost of that move).

        A diagonal move is longer by sqrt(2), and is allowed only when both
        cells beside it are free, so the robot never cuts a wall corner.
        """
        x, y = cell
        for dx, dy in STRAIGHT:
            target = (x + dx, y + dy)
            if self.is_free(target):
                yield target, self.entry_cost(target)
        if diagonal:
            for dx, dy in DIAGONAL:
                target = (x + dx, y + dy)
                if (
                    self.is_free(target)
                    and self.is_free((x + dx, y))
                    and self.is_free((x, y + dy))
                ):
                    yield target, math.sqrt(2) * self.entry_cost(target)

    def path_cost(self, path: Iterable[Cell], diagonal: bool = False) -> float:
        """Total cost of a path. Raises ValueError if any move is illegal."""
        path = list(path)
        if not path or not self.is_free(path[0]):
            raise ValueError("a path must start on a free cell")
        total = 0
        for here, there in zip(path, path[1:]):
            moves = dict(self.neighbours(here, diagonal))
            if there not in moves:
                raise ValueError(f"illegal move {here} -> {there}")
            total += moves[there]
        return total

    def check_endpoints(self, start: Cell, goal: Cell) -> None:
        """Raise ValueError if start or goal is a wall or outside the grid."""
        for name, cell in (("start", start), ("goal", goal)):
            if not self.is_free(cell):
                raise ValueError(f"{name} {cell} is not a free cell")
