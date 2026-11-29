# Benchmark

Made by `python scripts/benchmark.py`. Do not edit by hand.

- **Machine:** 11th Gen Intel(R) Core(TM) i5-1145G7 @ 2.60GHz, Windows 11, CPython 3.13.5
- **Date:** 2026-11-30
- **Seeds:** 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20 (the original maze is fixed)
- **Time:** best of 5 runs per map, with the solvers taking turns
- Every number except *cheapest* is the average over the group's maps
- **Cheapest:** maps on which the solver's cost was the lowest of the four
- **Nodes:** cells taken off the frontier and processed, the goal included

## Original maze 28x26, 4 directions (1 map)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 69.0 | 1/1 | 69.0 | 397.0 | 0.66 |
| DFS | 125.0 | 0/1 | 125.0 | 329.0 | 0.66 |
| A* | 69.0 | 1/1 | 69.0 | 334.0 | 0.97 |
| Dijkstra | 69.0 | 1/1 | 69.0 | 401.0 | 0.77 |

## Original maze 28x26, 8 directions (1 map)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 64.3 | 1/1 | 61.0 | 401.0 | 1.63 |
| DFS | 94.3 | 0/1 | 81.0 | 343.0 | 1.46 |
| A* | 64.3 | 1/1 | 61.0 | 344.0 | 2.12 |
| Dijkstra | 64.3 | 1/1 | 61.0 | 402.0 | 1.78 |

## Looped maze 41x31, 4 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 100.6 | 20/20 | 100.6 | 650.1 | 1.00 |
| DFS | 220.8 | 0/20 | 220.8 | 457.7 | 0.91 |
| A* | 100.6 | 20/20 | 100.6 | 357.1 | 0.90 |
| Dijkstra | 100.6 | 20/20 | 100.6 | 652.5 | 1.15 |

## Looped maze 41x31, 8 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 100.6 | 20/20 | 100.6 | 650.1 | 1.79 |
| DFS | 220.8 | 0/20 | 220.8 | 457.7 | 1.62 |
| A* | 100.6 | 20/20 | 100.6 | 454.3 | 1.81 |
| Dijkstra | 100.6 | 20/20 | 100.6 | 652.5 | 1.86 |

## Random obstacles 41x31, 4 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 74.7 | 20/20 | 74.7 | 841.0 | 1.28 |
| DFS | 191.8 | 0/20 | 191.8 | 552.9 | 1.06 |
| A* | 74.7 | 20/20 | 74.7 | 272.8 | 0.86 |
| Dijkstra | 74.7 | 20/20 | 74.7 | 843.9 | 1.61 |

## Random obstacles 41x31, 8 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 65.7 | 19/20 | 59.0 | 834.5 | 3.04 |
| DFS | 175.7 | 0/20 | 146.7 | 494.4 | 2.17 |
| A* | 65.6 | 20/20 | 59.0 | 409.9 | 2.34 |
| Dijkstra | 65.6 | 20/20 | 59.0 | 838.6 | 3.40 |

## Weighted rooms 41x31, 4 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 242.0 | 0/20 | 70.0 | 981.0 | 1.61 |
| DFS | 1009.8 | 0/20 | 277.6 | 522.9 | 1.27 |
| A* | 179.9 | 20/20 | 73.9 | 817.1 | 2.28 |
| Dijkstra | 179.9 | 20/20 | 73.5 | 931.2 | 1.97 |

## Weighted rooms 41x31, 8 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 217.7 | 0/20 | 54.5 | 980.4 | 4.06 |
| DFS | 729.2 | 0/20 | 150.7 | 428.9 | 2.24 |
| A* | 160.8 | 20/20 | 60.8 | 847.2 | 5.11 |
| Dijkstra | 160.8 | 20/20 | 60.8 | 940.3 | 4.44 |

## Looped maze 99x71, 4 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 239.8 | 20/20 | 239.8 | 3677.8 | 5.56 |
| DFS | 1071.8 | 0/20 | 1071.8 | 2669.2 | 5.38 |
| A* | 239.8 | 20/20 | 239.8 | 2217.4 | 5.97 |
| Dijkstra | 239.8 | 20/20 | 239.8 | 3681.0 | 7.02 |

## Looped maze 99x71, 8 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 239.8 | 20/20 | 239.8 | 3677.8 | 9.89 |
| DFS | 1071.8 | 0/20 | 1071.8 | 2669.2 | 9.44 |
| A* | 239.8 | 20/20 | 239.8 | 2793.0 | 11.85 |
| Dijkstra | 239.8 | 20/20 | 239.8 | 3681.0 | 11.49 |

## Random obstacles 99x71, 4 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 172.1 | 20/20 | 172.1 | 4768.6 | 7.31 |
| DFS | 902.3 | 0/20 | 902.3 | 2962.5 | 5.84 |
| A* | 172.1 | 20/20 | 172.1 | 1525.9 | 5.19 |
| Dijkstra | 172.1 | 20/20 | 172.1 | 4770.1 | 10.36 |

## Random obstacles 99x71, 8 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 151.1 | 9/20 | 134.6 | 4763.3 | 19.03 |
| DFS | 997.9 | 0/20 | 819.4 | 2559.8 | 13.05 |
| A* | 150.7 | 20/20 | 135.1 | 2547.5 | 16.67 |
| Dijkstra | 150.7 | 20/20 | 135.1 | 4767.4 | 22.58 |

## Weighted rooms 99x71, 4 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 594.4 | 0/20 | 168.0 | 5359.0 | 9.49 |
| DFS | 5166.6 | 0/20 | 1416.5 | 3126.8 | 7.86 |
| A* | 397.1 | 20/20 | 180.5 | 4981.0 | 16.18 |
| Dijkstra | 397.1 | 20/20 | 180.4 | 5314.8 | 13.65 |

## Weighted rooms 99x71, 8 directions (20 maps)

| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |
|---|---:|---:|---:|---:|---:|
| BFS | 510.8 | 0/20 | 129.1 | 5358.6 | 23.95 |
| DFS | 2514.9 | 0/20 | 536.2 | 2026.7 | 10.98 |
| A* | 352.0 | 20/20 | 145.3 | 4997.1 | 33.04 |
| Dijkstra | 352.0 | 20/20 | 145.3 | 5322.0 | 28.27 |
