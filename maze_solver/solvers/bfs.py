"""Breadth-first search."""

from collections.abc import Callable

from ..grid import Cell, Grid
from ..result import SearchResult


def bfs(
    grid: Grid,
    start: Cell,
    goal: Cell,
    diagonal: bool = False,
    on_expand: Callable[[Cell], None] | None = None,
) -> SearchResult:
    """Path with the fewest steps. Ignores terrain cost while searching."""
    raise NotImplementedError("bfs: CP-4")
