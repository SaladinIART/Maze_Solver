"""Distance estimates for A*, measured in cells."""

from .grid import Cell


def manhattan(a: Cell, b: Cell) -> float:
    """Fewest steps from a to b with 4-direction moves and no walls."""
    raise NotImplementedError("manhattan: CP-4")


def octile(a: Cell, b: Cell) -> float:
    """Shortest length from a to b with 8-direction moves and no walls."""
    raise NotImplementedError("octile: CP-4")
