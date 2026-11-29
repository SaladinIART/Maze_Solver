"""Distance estimates for A*, measured in cells."""

import math

from .grid import Cell


def manhattan(a: Cell, b: Cell) -> float:
    """Fewest steps from a to b with 4-direction moves and no walls."""
    sideways = abs(a[0] - b[0])
    vertical = abs(a[1] - b[1])
    return sideways + vertical


def octile(a: Cell, b: Cell) -> float:
    """Shortest length from a to b with 8-direction moves and no walls."""
    sideways = abs(a[0] - b[0])
    vertical = abs(a[1] - b[1])
    diagonal = min(sideways, vertical)
    straight = max(sideways, vertical) - diagonal
    return diagonal * math.sqrt(2) + straight
