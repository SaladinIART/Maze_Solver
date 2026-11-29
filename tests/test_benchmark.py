import importlib.util
import itertools
import json
from pathlib import Path

import pytest

from maze_solver import Grid, SearchResult
from maze_solver.maps import Map
from maze_solver.solvers import SOLVERS

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("benchmark", REPO / "scripts" / "benchmark.py")
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)

SMALL = {"sizes": [(15, 11)], "seeds": [1, 2, 3], "runs": 1}
SLOW_GROUND = Map("slow", Grid.from_text(".9.\n..."), (0, 0), (2, 0))
BLOCKED = Map("blocked", Grid.from_text(".#."), (0, 0), (2, 0))


@pytest.fixture
def saved(tmp_path):
    benchmark.main([], tmp_path, **SMALL)
    return tmp_path


def test_one_command_makes_the_table(saved):
    text = (saved / "benchmark.md").read_text(encoding="utf-8")
    data = json.loads((saved / "benchmark.json").read_text(encoding="utf-8"))
    assert "**Seeds:** 1, 2, 3 " in text
    assert data["machine"]["processor"] in text and data["machine"]["python"] in text
    assert all(data["machine"].values())
    assert "| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |" in text
    assert len(data["groups"]) == 8  # original and three kinds, in 4 and 8 directions
    assert {(g["maps"], g["directions"], g["count"]) for g in data["groups"]} == {
        (title, directions, count)
        for title, count in [
            ("Original maze 28x26", 1),
            ("Looped maze 15x11", 3),
            ("Random obstacles 15x11", 3),
            ("Weighted rooms 15x11", 3),
        ]
        for directions in (4, 8)
    }
    for group in data["groups"]:
        assert list(group["solvers"]) == list(SOLVERS)
        assert all(row["ms"] > 0 for row in group["solvers"].values())


def test_maps_use_the_stated_sizes_and_seeds():
    groups = dict(benchmark.map_groups([(15, 11)], [3, 8]))
    for title, kind in [("Looped maze", "looped"), ("Random obstacles", "random"), ("Weighted rooms", "rooms")]:
        assert [made.name for made in groups[f"{title} 15x11"]] == [f"{kind}-15x11-3", f"{kind}-15x11-8"]


def test_numbers_are_averages_of_the_solver_results():
    maps = [SLOW_GROUND, Map("open", Grid(4, 3), (0, 0), (3, 2))]
    for diagonal in (False, True):
        group = benchmark.measure_group("two", maps, diagonal, runs=1)
        assert (group["directions"], group["count"]) == (8 if diagonal else 4, 2)
        for name, row in group["solvers"].items():
            found = [SOLVERS[name](m.grid, m.start, m.goal, diagonal) for m in maps]
            assert row["cost"] == round(sum(r.cost for r in found) / 2, 3)
            assert row["steps"] == sum(r.steps for r in found) / 2
            assert row["nodes"] == sum(r.expanded for r in found) / 2


def test_cheapest_counts_only_the_lowest_cost():
    rows = benchmark.measure_group("slow", [SLOW_GROUND], False, runs=1)["solvers"]
    assert rows["bfs"]["cost"] == 10 and rows["bfs"]["cheapest"] == 0
    assert rows["astar"]["cost"] == rows["dijkstra"]["cost"] == 4
    assert rows["astar"]["cheapest"] == rows["dijkstra"]["cheapest"] == 1


def test_table_shows_the_measured_numbers():
    results = benchmark.measure(**SMALL)
    results["groups"] = results["groups"][:1]
    results["groups"][0]["solvers"]["astar"] = {"cost": 1.25, "cheapest": 1, "steps": 2, "nodes": 34.5, "ms": 5.678}
    assert "| A* | 1.2 | 1/1 | 2.0 | 34.5 | 5.68 |" in benchmark.as_table(results)


def test_time_is_the_best_run_and_solvers_take_turns(monkeypatch):
    order, durations = [], {}
    clock = [0.0]

    def fake(name):
        def solve(grid, start, goal, diagonal):
            order.append(name)
            clock[0] += next(durations[name])
            return SearchResult((start, (1, 0), goal), 2, 1)

        return solve

    for number, name in enumerate(SOLVERS):
        durations[name] = itertools.chain([9, 3 + number, 5, 7])
    monkeypatch.setattr(benchmark, "SOLVERS", {name: fake(name) for name in list(SOLVERS)})
    monkeypatch.setattr(benchmark, "perf_counter", lambda: clock[0])
    made = Map("row", Grid(3, 1), (0, 0), (2, 0))
    measured = benchmark.measure_map(made, False, runs=4)
    assert [measured[name][1] for name in SOLVERS] == [3, 4, 5, 5]
    rounds = [order[i : i + 4] for i in range(0, 16, 4)]
    assert all(sorted(one) == sorted(SOLVERS) for one in rounds)
    assert len({one[0] for one in rounds}) == 4, "each solver must go first once"


def test_no_route_is_an_error():
    with pytest.raises(RuntimeError, match="no route"):
        benchmark.measure_map(BLOCKED, False, runs=1)


def test_wrong_cost_is_an_error(monkeypatch):
    wrong = dict(SOLVERS, dfs=lambda *_: SearchResult(((0, 0), (1, 0)), 7, 2))
    monkeypatch.setattr(benchmark, "SOLVERS", wrong)
    with pytest.raises(RuntimeError, match="wrong cost"):
        benchmark.measure_map(Map("two", Grid(2, 1), (0, 0), (1, 0)), False, runs=1)


def test_changing_results_are_an_error(monkeypatch):
    nodes = itertools.count(1)
    changing = dict(SOLVERS, dfs=lambda *_: SearchResult(((0, 0), (1, 0)), 1, next(nodes)))
    monkeypatch.setattr(benchmark, "SOLVERS", changing)
    with pytest.raises(RuntimeError, match="two different results"):
        benchmark.measure_map(Map("two", Grid(2, 1), (0, 0), (1, 0)), False, runs=2)


def test_collector_is_switched_back_on(monkeypatch):
    import gc

    seen = []
    monkeypatch.setattr(benchmark, "measure_group", lambda *_: seen.append(gc.isenabled()))
    benchmark.measure(**SMALL)
    assert seen and not any(seen) and gc.isenabled()


def test_check_accepts_other_times_and_machines(saved, capsys):
    path = saved / "benchmark.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["machine"]["processor"] = "another"
    data["groups"][0]["solvers"]["bfs"]["ms"] = 99.0
    path.write_text(json.dumps(data), encoding="utf-8")
    (saved / "benchmark.md").write_text(benchmark.as_table(data), encoding="utf-8", newline="\n")
    benchmark.main(["--check"], saved, **SMALL)
    assert "Matches" in capsys.readouterr().out


@pytest.mark.parametrize("key", ["cost", "nodes", "steps", "cheapest"])
def test_check_rejects_other_results(saved, key):
    path = saved / "benchmark.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["groups"][0]["solvers"]["bfs"][key] += 1
    path.write_text(json.dumps(data), encoding="utf-8")
    (saved / "benchmark.md").write_text(benchmark.as_table(data), encoding="utf-8", newline="\n")
    with pytest.raises(SystemExit, match="MISMATCH: cost"):
        benchmark.main(["--check"], saved, **SMALL)


def test_check_rejects_an_edited_table(saved):
    path = saved / "benchmark.md"
    path.write_text(path.read_text(encoding="utf-8").replace("| BFS |", "| BFS! |"), encoding="utf-8")
    with pytest.raises(SystemExit, match="MISMATCH: benchmark.md"):
        benchmark.main(["--check"], saved, **SMALL)


def test_check_changes_nothing(saved):
    before = [(saved / name).read_bytes() for name in ("benchmark.json", "benchmark.md")]
    benchmark.main(["--check"], saved, **SMALL)
    assert before == [(saved / name).read_bytes() for name in ("benchmark.json", "benchmark.md")]


def test_check_needs_saved_results(tmp_path):
    with pytest.raises(SystemExit, match="No saved"):
        benchmark.main(["--check"], tmp_path, **SMALL)
