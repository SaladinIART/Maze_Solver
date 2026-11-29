"""A finished search that can be replayed. No pygame here.

The solver runs to the end before anything is drawn, so drawing cannot affect
the measured time, and the window can close at any point of the replay.
"""

from time import perf_counter

from .grid import Cell
from .maps import Map
from .solvers import SOLVERS

NAMES = {"bfs": "BFS", "dfs": "DFS", "astar": "A*", "dijkstra": "Dijkstra"}


class Playback:
    def __init__(self, made: Map, solver: str, diagonal: bool = False):
        solve = SOLVERS[solver]
        begin = perf_counter()
        self.result = solve(made.grid, made.start, made.goal, diagonal)
        self.seconds = perf_counter() - begin
        # Recorded in a second run, so that the timed run has no callback.
        self.expanded: list[Cell] = []
        solve(made.grid, made.start, made.goal, diagonal, self.expanded.append)
        self.solver = solver
        self._position = 0.0

    @property
    def shown(self) -> list[Cell]:
        """The cells expanded so far, in order."""
        return self.expanded[: int(self._position)]

    @property
    def finished(self) -> bool:
        return self._position >= len(self.expanded)

    @property
    def path(self) -> tuple[Cell, ...]:
        """The route, once the replay has reached the end. Empty if there is none."""
        return (self.result.path or ()) if self.finished else ()

    def advance(self, cells: float) -> None:
        self._position = min(self._position + cells, len(self.expanded))

    def skip(self) -> None:
        self._position = len(self.expanded)

    @property
    def status(self) -> str:
        name = NAMES[self.solver]
        if not self.finished:
            return f"{name}: searching, {len(self.shown)} nodes"
        nodes_and_time = f"{self.result.expanded} nodes   {self.seconds * 1000:.2f} ms"
        if not self.result.found:
            return f"{name}: No path   {nodes_and_time}"
        return (
            f"{name}: {self.result.steps} steps   cost {round(self.result.cost, 2):g}   {nodes_and_time}"
        )
