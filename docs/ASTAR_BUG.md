# Case study: the A\* that was not A\*

The A\* in v1.31 found a path, looked right on screen, and was usually not the shortest. This page covers the cause, how far off it was, the fix and what now catches it.

The measurements come from `python scripts/reproduce_astar_bug.py`, which runs the original v1.31 code from git. The numbers are saved in [astar_bug_v1.31.json](../results/astar_bug_v1.31.json).

## The cause: two units in one sum

A\* picks the cell with the lowest `f = g + h`:

- `g` is the cost so far
- `h` is an estimate of the cost still to go

From v1.31:

```python
tentative_g_cost = g_cost[current] + 1                    # one per cell
f_cost = tentative_g_cost + heuristic(neighbor, goal)     # pixels: 20 per cell

def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])            # a and b are pixel positions
```

A cell that is 4 steps from the goal gets `h = 80`. A\* is guaranteed to be shortest only if `h` never overestimates (an *admissible* heuristic). This one overestimates 20 times over, so `h` drowns out `g`. The search runs toward whatever looks nearest and hardly counts the steps it has already taken.

## By hand: a 5x3 grid

Start `S` is x=0, y=0. Goal `G` is x=4, y=2. The shortest path is 6 steps.

```
S.#..        v1.31: 8 steps      correct: 6 steps
.....        S . # . .           S . # . .
...#G        o . o o o           o o o o o
             o o o # G           . . . # G
```

v1.31 expands S, then (0,1), (0,2), (1,2) and (2,2), and is blocked by the wall at (3,2). From (2,2) it can go up to (2,1). It must now choose:

| Cell | `g` | Cells to goal | v1.31 `f = g + 20 × cells` | Correct `f = g + cells` |
|---|---:|---:|---:|---:|
| (2,1), through the dead end | 5 | 3 | **65**, taken next | 8 |
| (1,1), direct | 2 | 4 | 82 | **6**, taken next |

v1.31 takes (2,1) and reaches the goal in 8 steps. (1,1) was the way to 6, but it was still waiting. The correct sum sees that 5 steps have already been spent on (2,1), and takes (1,1) first.

## How bad it was

28x26 grids, 30% walls, corner to corner, 4 directions, 1,000 grids per seed:

| Seed | Solvable | Longer than shortest | Worst extra steps | Mean extra steps | Longer, heuristic in cells |
|---:|---:|---:|---:|---:|---:|
| 1 | 501 | 472 | 30 | 7.65 | 0 |
| 2 | 537 | 512 | 32 | 7.85 | 0 |
| 3 | 464 | 441 | 30 | 7.42 | 0 |
| 4 | 483 | 448 | 30 | 7.77 | 0 |
| 5 | 527 | 496 | 28 | 7.40 | 0 |
| **All** | **2,512** | **2,369 (94.3%)** | **32** | | **0** |

The last column runs the same v1.31 code with only the heuristic's unit changed. That isolates the cause.

## Why it stayed hidden

On the maze built into v1.31, the faulty A\* returns 69 steps. So does BFS, and 69 is the shortest. One map where the answer happens to be right is not evidence that the algorithm is right. A correct A\* must be shortest on every map.

## The fix

- Positions are cells everywhere. Pixels exist only in the viewer.
- Manhattan distance for 4 directions and octile distance for 8, both in cells.
- The estimate is multiplied by the cheapest ground on the map, so that ground cheaper than 1 cannot cause the same fault again.

## What catches it now

- A test for the heuristic's unit: one cell apart must give 1.
- A\* and Dijkstra must match an independent reference on 500 random grids and 200 weighted grids, in 4 and 8 directions.
- A\* must match Dijkstra on larger maps, with ground costs above and below 1.
- The 5x3 grid above is a test.

## Found by

An AI-assisted review of the repository, before the v2 rewrite.
