"""A* search."""

import heapq
from collections.abc import Callable

from ..grid import Cell, Grid
from ..heuristics import manhattan, octile
from ..result import SearchResult


def astar(
    grid: Grid,
    start: Cell,
    goal: Cell,
    diagonal: bool = False,
    on_expand: Callable[[Cell], None] | None = None,
) -> SearchResult:
    """Cheapest path, guided by a heuristic that never overestimates."""
    grid.check_endpoints(start, goal)
    estimate = octile if diagonal else manhattan
    cheapest_step = grid.lowest_cost  # keeps the estimate from ever being too high

    def h(cell: Cell) -> float:
        return cheapest_step * estimate(cell, goal)

    expanded = 0
    g = {start: 0}  # cheapest known cost from the start
    parents = {start: None}
    frontier = [(h(start), h(start), start)]  # f, then h to break ties, then cell
    closed = set()

    while frontier:
        _f, _h, current = heapq.heappop(frontier)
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
                heapq.heappush(frontier, (new_g + h(neighbour), h(neighbour), neighbour))

    if goal not in closed:
        return SearchResult(None, None, expanded)

    path = [goal]
    while path[-1] != start:
        path.append(parents[path[-1]])
    path.reverse()

    return SearchResult(tuple(path), g[goal], expanded)
