"""Independent reference. It shares no code with the package on purpose."""

import math


def cheapest(rows, start, goal, diagonal):
    """Relax every cell until nothing improves. Slow and simple. None = no route."""
    height, width = len(rows), len(rows[0])

    def free(x, y):
        return 0 <= x < width and 0 <= y < height and rows[y][x] != "#"

    best = {(x, y): math.inf for y in range(height) for x in range(width) if free(x, y)}
    best[start] = 0
    arrivals = []  # (from, to, cost)
    for x, y in best:
        weight = 1 if rows[y][x] == "." else int(rows[y][x])
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                px, py = x - dx, y - dy
                if (dx, dy) == (0, 0) or not free(px, py):
                    continue
                if dx and dy and not (diagonal and free(px, y) and free(x, py)):
                    continue
                length = math.sqrt(2) if dx and dy else 1
                arrivals.append(((px, py), (x, y), length * weight))

    changed = True
    while changed:
        changed = False
        for before, after, cost in arrivals:
            if best[before] + cost < best[after] - 1e-9:
                best[after] = best[before] + cost
                changed = True
    return None if math.isinf(best[goal]) else best[goal]


def fewest_steps(rows, start, goal, diagonal):
    """Fewest moves, every move counting 1. None = no route."""
    height, width = len(rows), len(rows[0])
    free = {(x, y) for y in range(height) for x in range(width) if rows[y][x] != "#"}
    front, seen, steps = {start}, {start}, 0
    while front:
        if goal in front:
            return steps
        grown = set()
        for x, y in front:
            grown |= {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)}
            if diagonal:
                for dx in (-1, 1):
                    for dy in (-1, 1):
                        if {(x + dx, y), (x, y + dy)} <= free:
                            grown.add((x + dx, y + dy))
        front = (grown & free) - seen
        seen |= front
        steps += 1
    return None
