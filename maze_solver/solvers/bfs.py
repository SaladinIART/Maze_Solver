"""Breadth-first search."""

from collections import deque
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
    grid.check_endpoints(start, goal)
    expanded = 0

    queue = deque([start])
    parents = {start: None}

    while queue:
        current = queue.popleft()
        expanded += 1
        if on_expand:
            on_expand(current)
        if current == goal:
            break
        for neighbour, cost in grid.neighbours(current, diagonal):
            if neighbour not in parents:
                parents[neighbour] = current
                queue.append(neighbour)

    if goal not in parents:
        return SearchResult(None, None, expanded)

    path = [goal]
    while path[-1] != start:
        path.append(parents[path[-1]])
    path.reverse()

    return SearchResult(tuple(path), grid.path_cost(path, diagonal), expanded)
