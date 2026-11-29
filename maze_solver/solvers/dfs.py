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
    grid.check_endpoints(start, goal)
    expanded = 0

    stack = [start]
    parents = {start: None}

    while stack:
        current = stack.pop()
        expanded += 1
        if on_expand:
            on_expand(current)
        if current == goal:
            break
        for neighbour, cost in grid.neighbours(current, diagonal):
            if neighbour not in parents:
                parents[neighbour] = current
                stack.append(neighbour)

    if goal not in parents:
        return SearchResult(None, None, expanded)

    path = [goal]
    while path[-1] != start:
        path.append(parents[path[-1]])
    path.reverse()

    return SearchResult(tuple(path), grid.path_cost(path, diagonal), expanded)
