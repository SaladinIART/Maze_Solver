"""Measure the A* fault in Maze_Solver v1.31 by running the original code.

In v1.31 each step costs 1 (cells), but the heuristic is measured in pixels
(20 per cell). It overestimates, so A* is not guaranteed to be shortest.

The original functions are read from git and run with a stand-in for pygame,
so no window opens and pygame does not need to be installed.

    python scripts/reproduce_astar_bug.py            print and save results
    python scripts/reproduce_astar_bug.py --check    compare with saved results
"""

import argparse
import ast
import json
import random
import subprocess
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RESULTS = REPO / "results" / "astar_bug_v1.31.json"

# Tag v1.31. The full commit id also works in a clone without the tag.
COMMIT = "85d28ce1f492994a2a5bd86ea1b38b93c7ffaf18"
SOURCE = "Maze_Solver_v1.31.py"

CELL = 20  # pixels per cell in v1.31
COLS, ROWS = 28, 26
ORIGINAL_ROWS = 28  # v1.31 accepts y < 560, two rows more than its maze has
WALL_CHANCE = 0.3
GRIDS_PER_SEED = 1000
SEEDS = [1, 2, 3, 4, 5]
EXAMPLE = ["..#..", ".....", "...#."]  # small enough to follow by hand


def load_original():
    """Return the v1.31 namespace without its window loop, and a call counter."""
    shown = subprocess.run(
        ["git", "show", f"{COMMIT}:{SOURCE}"], cwd=REPO, capture_output=True
    )
    if shown.returncode != 0:
        sys.exit(f"Cannot read {SOURCE} at {COMMIT[:7]}; a full (not shallow) clone is needed.")

    tree = ast.parse(shown.stdout.decode("utf-8"), SOURCE)
    loops = [node for node in tree.body if isinstance(node, ast.While)]
    assert len(loops) == 1, "expected exactly one main loop in the original"
    tree.body.remove(loops[0])

    expanded = [0]

    def rect(_screen, color, _area):
        if color == namespace["VISITED_COLOR"]:
            expanded[0] += 1  # v1.31 draws this once per expanded cell

    def nothing(*_args, **_kwargs):
        return None

    fake = types.ModuleType("pygame")
    fake.init = nothing
    fake.display = types.SimpleNamespace(
        set_mode=nothing, set_caption=nothing, flip=nothing
    )
    fake.draw = types.SimpleNamespace(rect=rect)
    fake.event = types.SimpleNamespace(get=lambda: [])
    fake.time = types.SimpleNamespace(delay=nothing)

    namespace = {"__name__": "maze_solver_v1_31"}
    previous = sys.modules.get("pygame")
    sys.modules["pygame"] = fake
    try:
        exec(compile(tree, SOURCE, "exec"), namespace)
    finally:
        if previous is None:
            del sys.modules["pygame"]
        else:
            sys.modules["pygame"] = previous
    return namespace, expanded


class Original:
    """Runs the v1.31 solvers on a grid of 0 (free) and 1 (wall)."""

    def __init__(self):
        self.ns, self.expanded = load_original()
        self.pixel_heuristic = self.ns["heuristic"]
        self.ns["reconstruct_path"] = self._capture

    def _capture(self, parents, start, goal):
        path = [goal]
        while path[-1] != start:
            path.append(parents[path[-1]])
        self.path = path[::-1]

    def _cell_heuristic(self, a, b):
        return self.pixel_heuristic(a, b) // CELL

    def run(self, solver, grid, start, goal, cell_units=False):
        """Return (steps or None, expanded cells). Only the heuristic's units vary."""
        walls = {
            (x * CELL, y * CELL)
            for y in range(ORIGINAL_ROWS)
            for x in range(COLS)
            if y >= len(grid) or grid[y][x]
        }
        self.ns["obstacles"] = walls
        self.ns["heuristic"] = self._cell_heuristic if cell_units else self.pixel_heuristic
        self.path = None
        self.expanded[0] = 0
        to_pixels = lambda cell: (cell[0] * CELL, cell[1] * CELL)
        self.ns[solver](to_pixels(start), to_pixels(goal))

        if self.path is None:
            return None, self.expanded[0]
        assert self.path[0] == to_pixels(start) and self.path[-1] == to_pixels(goal)
        assert not walls.intersection(self.path), "path goes through a wall"
        for a, b in zip(self.path, self.path[1:]):
            assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == CELL, "path jumps"
        return len(self.path) - 1, self.expanded[0]


def true_distance(grid, start, goal):
    """Independent check: grow the reachable area one step at a time."""
    free = {(x, y) for y, row in enumerate(grid) for x, v in enumerate(row) if not v}
    front, seen, steps = {start}, {start}, 0
    while front:
        if goal in front:
            return steps
        front = {
            (x + dx, y + dy)
            for x, y in front
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))
        } & free - seen
        seen |= front
        steps += 1
    return None


def random_grid(rng):
    grid = [[int(rng.random() < WALL_CHANCE) for _ in range(COLS)] for _ in range(ROWS)]
    grid[0][0] = grid[ROWS - 1][COLS - 1] = 0
    return grid


def measure_seed(original, seed):
    rng = random.Random(seed)
    start, goal = (0, 0), (COLS - 1, ROWS - 1)
    solvable = longer = longer_in_cells = worst = total_extra = 0
    for _ in range(GRIDS_PER_SEED):
        grid = random_grid(rng)
        best = true_distance(grid, start, goal)
        bfs = original.run("bfs", grid, start, goal)[0]
        shipped = original.run("a_star", grid, start, goal)[0]
        in_cells = original.run("a_star", grid, start, goal, cell_units=True)[0]
        assert bfs == best, "v1.31 BFS disagrees with the independent check"
        assert (shipped is None) == (in_cells is None) == (best is None)
        if best is None:
            continue
        solvable += 1
        longer += shipped > best
        longer_in_cells += in_cells > best
        worst = max(worst, shipped - best)
        total_extra += shipped - best
    return {
        "seed": seed,
        "grids": GRIDS_PER_SEED,
        "solvable": solvable,
        "shipped_longer_than_shortest": longer,
        "shipped_worst_extra_steps": worst,
        "shipped_mean_extra_steps": round(total_extra / solvable, 2),
        "cell_units_longer_than_shortest": longer_in_cells,
    }


def add_up(seeds):
    solvable = sum(one["solvable"] for one in seeds)
    longer = sum(one["shipped_longer_than_shortest"] for one in seeds)
    return {
        "solvable": solvable,
        "shipped_longer_than_shortest": longer,
        "shipped_longer_percent": round(100 * longer / solvable, 1),
        "shipped_worst_extra_steps": max(one["shipped_worst_extra_steps"] for one in seeds),
        "cell_units_longer_than_shortest": sum(one["cell_units_longer_than_shortest"] for one in seeds),
    }


def measure_example(original):
    """The fault on a tiny grid. A path entry such as 41 is the cell x=4, y=1."""
    cells = [[int(mark == "#") for mark in row] for row in EXAMPLE]
    grid = [row + [1] * (COLS - len(row)) for row in cells]  # walls up to v1.31's width
    start, goal = (0, 0), (len(EXAMPLE[0]) - 1, len(EXAMPLE) - 1)

    def run(cell_units):
        steps, expanded = original.run("a_star", grid, start, goal, cell_units)
        path = ["".join(str(v // CELL) for v in cell) for cell in original.path]
        return {"steps": steps, "expanded": expanded, "path_xy": " ".join(path)}

    return {
        "grid": EXAMPLE,
        "shortest": true_distance(cells, start, goal),
        "a_star_shipped": run(False),
        "a_star_cell_units": run(True),
    }


def measure_built_in(original):
    grid = original.ns["complex_maze"]
    start, goal = (tuple(v // CELL for v in original.ns[k]) for k in ("start_pos", "goal_pos"))
    runs = {
        "bfs": original.run("bfs", grid, start, goal),
        "dfs": original.run("dfs", grid, start, goal),
        "a_star_shipped": original.run("a_star", grid, start, goal),
        "a_star_cell_units": original.run("a_star", grid, start, goal, cell_units=True),
    }
    return {name: {"steps": s, "expanded": n} for name, (s, n) in runs.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with saved results")
    args = parser.parse_args()

    original = Original()
    seeds = [measure_seed(original, seed) for seed in SEEDS]
    results = {
        "source": f"{SOURCE} at {COMMIT[:7]}",
        "setup": f"{COLS}x{ROWS} grids, {WALL_CHANCE:.0%} walls, corner to corner, 4 directions",
        "random_grids": seeds,
        "all_seeds": add_up(seeds),
        "example": measure_example(original),
        "built_in_maze": measure_built_in(original),
    }
    text = json.dumps(results, indent=2) + "\n"
    print(text, end="")

    if args.check:
        if not RESULTS.exists() or RESULTS.read_text(encoding="utf-8") != text:
            sys.exit(f"MISMATCH with {RESULTS.relative_to(REPO)}")
        print("Matches saved results.")
    else:
        RESULTS.parent.mkdir(exist_ok=True)
        RESULTS.write_text(text, encoding="utf-8", newline="\n")
        print(f"Saved {RESULTS.relative_to(REPO)}")


if __name__ == "__main__":
    main()
