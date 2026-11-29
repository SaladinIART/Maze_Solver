"""Dijkstra search."""

from collections.abc import Callable

from ..grid import Cell, Grid
from ..result import SearchResult


def dijkstra(
    grid: Grid,
    start: Cell,
    goal: Cell,
    diagonal: bool = False,
    on_expand: Callable[[Cell], None] | None = None,
) -> SearchResult:
    """Cheapest path, with no heuristic."""
    raise NotImplementedError("dijkstra: CP-5")
