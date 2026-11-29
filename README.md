# Maze Solver

[![tests](https://github.com/SaladinIART/Maze_Solver/actions/workflows/tests.yml/badge.svg)](https://github.com/SaladinIART/Maze_Solver/actions/workflows/tests.yml)

Grid path planning in Python: **BFS, DFS, A\* and Dijkstra** behind one interface, with seeded maps, a viewer, a benchmark and independent tests.

![The four solvers on the same map](docs/solvers.gif)

*One map, four solvers, the same replay speed. Darker ground costs more to cross; blue cells have been processed. BFS takes the fewest steps but pays more than double. A\* and Dijkstra find the cheapest route, and on this map A\* processes about half as many cells.*

## The bug that started v2

The old version's A\* was not a correct A\*. It counted steps in cells and measured the remaining distance in pixels, at 20 pixels per cell, so it overestimated and could settle for a long route.

- It returned a path longer than the shortest on **2,369 of 2,512** solvable random grids (**94.3%**).
- On its own built-in maze it returned the shortest path, so it looked right on screen.
- With the same code and the distance in cells, it was shortest on all 2,512.

The [case study](docs/ASTAR_BUG.md) has a 5x3 example you can follow by hand. `python scripts/reproduce_astar_bug.py` measures all of this by running the original code from git.

## Run it

Python 3.10 or newer.

```
git clone https://github.com/SaladinIART/Maze_Solver.git
cd Maze_Solver
pip install -e ".[viewer]"
python -m maze_solver.viewer
```

| Key | Action |
|---|---|
| 1, 2, 3, 4 | BFS, DFS, A\*, Dijkstra |
| Space | Skip to the end |
| M / N | Next map type / next seed |
| X | Diagonal moves on or off |
| Click a cell | Add or remove a wall (block the goal to see "No path") |
| Esc | Quit |

`python -m maze_solver.viewer --help` lists the map, size, seed and speed options.

## Which solver, and why

| Solver | Takes next | Cheapest route? |
|---|---|---|
| BFS | The cell found first | Only if every move costs the same; always the fewest steps |
| DFS | The cell found last | No |
| Dijkstra | The cell that is cheapest to reach | Yes |
| A\* | The lowest cost so far plus an estimate of the rest | Yes, if the estimate never overestimates |

A\* uses Manhattan distance for 4 directions and octile distance for 8, multiplied by the cheapest ground on the map, so it never overestimates. Diagonal moves are not allowed to cut a wall corner.

## Benchmark

99x71 maps, 4 directions, average of 20 seeds each:

| Solver | Random: cost | Random: nodes | Random: ms | Rooms: cost | Rooms: nodes | Rooms: ms |
|---|---:|---:|---:|---:|---:|---:|
| BFS | 172.1 | 4,769 | 7.3 | 594.4 | 5,359 | 9.5 |
| DFS | 902.3 | 2,962 | 5.8 | 5,166.6 | 3,127 | 7.9 |
| A\* | 172.1 | 1,526 | 5.2 | 397.1 | 4,981 | 16.2 |
| Dijkstra | 172.1 | 4,770 | 10.4 | 397.1 | 5,315 | 13.6 |

Nodes are cells taken off the frontier and processed.

**A\* is not always faster.** It processed fewer cells than Dijkstra in all 14 groups measured, but took longer in 7 of them. Each cell costs it extra work for the estimate, and it first scans the map for the cheapest ground. The estimate saves a lot on random obstacles. It saves little in rooms, where it assumes the cheapest ground everywhere.

[Full tables, machine and seeds](results/benchmark.md), rebuilt by `python scripts/benchmark.py`.

## How it is checked

```
pip install -e ".[test]"
pytest
```

- **Independent reference:** BFS, A\* and Dijkstra are compared with separate, simpler code in [tests/oracle.py](tests/oracle.py), on hundreds of random grids.
- **Every solver, on those grids:** the path must be legal, its cost must match a recount, and no cell may be processed twice.
- **Seeded maps:** tests fail if a seed starts to produce a different map.
- **Published numbers:** GitHub reruns the bug measurement and the benchmark's cost and node counts on Linux and Windows, and [tests/test_docs.py](tests/test_docs.py) checks the numbers quoted on this page and in the case study against the saved results.

## Layout

| Path | Contents |
|---|---|
| `maze_solver/solvers/` | The four solvers. None of them needs pygame |
| `maze_solver/grid.py`, `heuristics.py`, `result.py` | Map, distance estimates, shared result |
| `maze_solver/maps.py` | Looped mazes, random obstacles, weighted rooms, the original maze |
| `maze_solver/playback.py`, `viewer.py` | Replay of a finished search; pygame window |
| `scripts/` | Bug measurement, benchmark, GIF |
| `results/`, `docs/` | Saved measurements, case study |

## Limits

- Known, fixed grids and a point robot: no sensing, robot size or replanning yet. Those are planned for v2.1, in simulation.
- Times are for plain Python on one laptop. Cost and node counts are the machine-independent part.

## Authorship

v1.31 is the original project; its scripts are kept at [commit 85d28ce](https://github.com/SaladinIART/Maze_Solver/tree/85d28ce1f492994a2a5bd86ea1b38b93c7ffaf18). Version 2 is AI-assisted: the owner set the scope and made the design decisions, and Claude (Anthropic) wrote most of the code, tests and documentation. The A\* bug was found during an AI-assisted review.

## License

Apache-2.0. See [LICENSE](LICENSE).
