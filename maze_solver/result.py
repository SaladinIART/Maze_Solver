"""What every solver returns."""

from dataclasses import dataclass

from .grid import Cell


@dataclass(frozen=True)
class SearchResult:
    """`path` runs from start to goal inclusive. No route: path and cost are None."""

    path: tuple[Cell, ...] | None
    cost: float | None
    expanded: int  # cells taken off the frontier and processed, the goal included

    def __post_init__(self):
        if (self.path is None) != (self.cost is None):
            raise ValueError("path and cost must both be set, or both be None")

    @property
    def found(self) -> bool:
        return self.path is not None

    @property
    def steps(self) -> int | None:
        return None if self.path is None else len(self.path) - 1
