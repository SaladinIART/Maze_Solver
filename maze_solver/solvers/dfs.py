"""Depth-first search."""

from collections.abc import Callable

from ..grid import Cell, Grid
from ..result import SearchResult


def dfs(
    grid: Grid,
    start: Cell,
    goal: Cell,
    diagonal: bool = False,
    on_expand: Callable[[Cell], None] | None = None,
) -> SearchResult:
    """Any legal path, with no promise that it is short."""
    raise NotImplementedError("dfs: CP-4")
