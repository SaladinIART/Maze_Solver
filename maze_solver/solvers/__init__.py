"""All solvers share one interface:

    solve(grid, start, goal, diagonal=False, on_expand=None) -> SearchResult

- Call grid.check_endpoints(start, goal) first.
- `on_expand(cell)`, if given, is called once per expanded cell. The viewer
  uses it, so solvers never need to know about drawing.
- No route returns SearchResult(None, None, expanded).
"""

from .astar import astar
from .bfs import bfs
from .dfs import dfs
from .dijkstra import dijkstra

SOLVERS = {"bfs": bfs, "dfs": dfs, "astar": astar, "dijkstra": dijkstra}
