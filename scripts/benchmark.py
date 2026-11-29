"""Compare the solvers on the same maps.

    python scripts/benchmark.py            measure, print and save the table
    python scripts/benchmark.py --check    compare cost and nodes with saved results

Every solver gets the same maps, start and goal. The time for one map is the
best of several runs, and the solvers take turns, so that a slow moment on the
machine does not fall on one solver only. Times depend on the machine, so
--check does not compare them.
"""

import argparse
import gc
import json
import math
import platform
import sys
from datetime import date
from pathlib import Path
from time import perf_counter

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from maze_solver.maps import looped_maze, original_maze, random_obstacles, weighted_rooms  # noqa: E402
from maze_solver.playback import NAMES  # noqa: E402
from maze_solver.solvers import SOLVERS  # noqa: E402

RESULTS = REPO / "results"
SIZES = [(41, 31), (99, 71)]
SEEDS = list(range(1, 21))
RUNS = 5
KINDS = {
    "Looped maze": looped_maze,
    "Random obstacles": random_obstacles,
    "Weighted rooms": weighted_rooms,
}


def map_groups(sizes=SIZES, seeds=SEEDS):
    """Yield (title, maps)."""
    yield "Original maze 28x26", [original_maze()]
    for width, height in sizes:
        for title, make in KINDS.items():
            yield f"{title} {width}x{height}", [make(width, height, seed) for seed in seeds]


def measure_map(made, diagonal, runs=RUNS):
    """Return {solver: (result, best seconds)} for one map."""
    names = list(SOLVERS)
    results, best = {}, dict.fromkeys(names, math.inf)
    for run in range(runs):
        shift = run % len(names)
        for name in names[shift:] + names[:shift]:
            begin = perf_counter()
            result = SOLVERS[name](made.grid, made.start, made.goal, diagonal)
            best[name] = min(best[name], perf_counter() - begin)
            if results.setdefault(name, result) != result:
                raise RuntimeError(f"{name} gave two different results on {made.name}")
    for name, result in results.items():
        if not result.found:
            raise RuntimeError(f"{name} found no route on {made.name}")
        if not math.isclose(result.cost, made.grid.path_cost(result.path, diagonal)):
            raise RuntimeError(f"{name} reported a wrong cost on {made.name}")
    return {name: (results[name], best[name]) for name in names}


def measure_group(title, maps, diagonal, runs=RUNS):
    """Average every solver over the maps of one group."""
    measured = [measure_map(made, diagonal, runs) for made in maps]
    rows = {}
    for name in SOLVERS:
        results = [one[name][0] for one in measured]
        cheapest = [min(result.cost for result, _ in one.values()) for one in measured]
        rows[name] = {
            "cost": round(sum(result.cost for result in results) / len(maps), 3),
            "cheapest": sum(math.isclose(r.cost, low) for r, low in zip(results, cheapest)),
            "steps": round(sum(result.steps for result in results) / len(maps), 3),
            "nodes": round(sum(result.expanded for result in results) / len(maps), 3),
            "ms": round(sum(one[name][1] for one in measured) / len(maps) * 1000, 3),
        }
    return {"maps": title, "directions": 8 if diagonal else 4, "count": len(maps), "solvers": rows}


def cpu_name():
    """The processor model. Nothing else about the machine is read."""
    try:
        if sys.platform == "win32":
            import winreg

            key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as opened:
                return winreg.QueryValueEx(opened, "ProcessorNameString")[0].strip()
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.machine() or "unknown processor"


def measure(sizes=SIZES, seeds=SEEDS, runs=RUNS):
    gc.collect()
    gc.disable()  # a collection would be charged to whichever solver is running
    try:
        groups = [
            measure_group(title, maps, diagonal, runs)
            for title, maps in map_groups(sizes, seeds)
            for diagonal in (False, True)
        ]
    finally:
        gc.enable()
    return {
        "machine": {
            "processor": cpu_name(),
            "system": f"{platform.system()} {platform.release()}",
            "python": f"{platform.python_implementation()} {platform.python_version()}",
            "date": date.today().isoformat(),
        },
        "seeds": list(seeds),
        "runs": runs,
        "groups": groups,
    }


def as_table(results):
    machine, seeds = results["machine"], results["seeds"]
    lines = [
        "# Benchmark",
        "",
        "Made by `python scripts/benchmark.py`. Do not edit by hand.",
        "",
        f"- **Machine:** {machine['processor']}, {machine['system']}, {machine['python']}",
        f"- **Date:** {machine['date']}",
        f"- **Seeds:** {', '.join(map(str, seeds))} (the original maze is fixed)",
        f"- **Time:** best of {results['runs']} runs per map, with the solvers taking turns",
        "- Every number except *cheapest* is the average over the group's maps",
        "- **Cheapest:** maps on which the solver's cost was the lowest of the four",
        "- **Nodes:** cells taken off the frontier and processed, the goal included",
        "",
    ]
    for group in results["groups"]:
        maps = "1 map" if group["count"] == 1 else f"{group['count']} maps"
        lines += [
            f"## {group['maps']}, {group['directions']} directions ({maps})",
            "",
            "| Solver | Cost | Cheapest | Steps | Nodes | Time (ms) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for name, row in group["solvers"].items():
            lines.append(
                f"| {NAMES[name]} | {row['cost']:.1f} | {row['cheapest']}/{group['count']} "
                f"| {row['steps']:.1f} | {row['nodes']:.1f} | {row['ms']:.2f} |"
            )
        lines.append("")
    return "\n".join(lines)


def same_everywhere(results):
    """The part of the results that does not depend on the machine."""
    groups = [
        {
            **group,
            "solvers": {
                name: {key: value for key, value in row.items() if key != "ms"}
                for name, row in group["solvers"].items()
            },
        }
        for group in results["groups"]
    ]
    return {"seeds": results["seeds"], "groups": groups}


def main(arguments=None, folder=RESULTS, **settings):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare cost and nodes with saved results")
    options = parser.parse_args(arguments)
    data, table = folder / "benchmark.json", folder / "benchmark.md"

    if options.check:
        if not data.exists() or not table.exists():
            sys.exit("No saved benchmark to compare with.")
        saved = json.loads(data.read_text(encoding="utf-8"))
        if table.read_text(encoding="utf-8") != as_table(saved):
            sys.exit("MISMATCH: benchmark.md was not made from benchmark.json")
        fresh = measure(**{"runs": 1, **settings})
        if same_everywhere(saved) != same_everywhere(fresh):
            sys.exit("MISMATCH: cost or nodes differ from benchmark.json")
        print("Matches saved results.")
        return

    results = measure(**settings)
    text = as_table(results)
    folder.mkdir(exist_ok=True)
    data.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n")
    table.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"Saved {data.name} and {table.name}")


if __name__ == "__main__":
    main()
