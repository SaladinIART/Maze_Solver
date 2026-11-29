"""Dijkstra search."""

import heapq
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
    grid.check_endpoints(start, goal)
    expanded = 0
    g = {start: 0}  # cheapest known cost from the start
    parents = {start: None}
    frontier = [(0, start)]
    closed = set()

    while frontier:
        _g, current = heapq.heappop(frontier)
        if current in closed:
            continue  # an older, more expensive entry for the same cell
        closed.add(current)
        expanded += 1
        if on_expand:
            on_expand(current)
        if current == goal:
            break
        for neighbour, cost in grid.neighbours(current, diagonal):
            if neighbour in closed:
                continue
            new_g = g[current] + cost
            if neighbour not in g or new_g < g[neighbour]:
                g[neighbour] = new_g
                parents[neighbour] = current
                heapq.heappush(frontier, (new_g, neighbour))

    if goal not in closed:
        return SearchResult(None, None, expanded)

    path = [goal]
    while path[-1] != start:
        path.append(parents[path[-1]])
    path.reverse()

    return SearchResult(tuple(path), g[goal], expanded)
