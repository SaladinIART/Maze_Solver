"""A* search."""

from collections.abc import Callable

from ..grid import Cell, Grid
from ..result import SearchResult


def astar(
    grid: Grid,
    start: Cell,
    goal: Cell,
    diagonal: bool = False,
    on_expand: Callable[[Cell], None] | None = None,
) -> SearchResult:
    """Cheapest path, guided by a heuristic that never overestimates."""
    raise NotImplementedError("astar: CP-4")
