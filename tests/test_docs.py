"""The numbers in the README and case study must be the saved results."""

import json
import re
from pathlib import Path

import pytest

from maze_solver import Grid
from maze_solver.maps import weighted_rooms
from maze_solver.playback import NAMES
from maze_solver.solvers import SOLVERS

REPO = Path(__file__).resolve().parent.parent
README = (REPO / "README.md").read_text(encoding="utf-8")
CASE = (REPO / "docs" / "ASTAR_BUG.md").read_text(encoding="utf-8")
BUG = json.loads((REPO / "results" / "astar_bug_v1.31.json").read_text(encoding="utf-8"))
GROUPS = json.loads((REPO / "results" / "benchmark.json").read_text(encoding="utf-8"))["groups"]
EXAMPLE = BUG["example"]


def benchmark_rows():
    def group(title):
        return next(g for g in GROUPS if g["maps"] == title and g["directions"] == 4)["solvers"]

    random, rooms = group("Random obstacles 99x71"), group("Weighted rooms 99x71")
    return [
        f"| {NAMES[name].replace('*', chr(92) + '*')} | "
        + " | ".join(
            f"{row[name]['cost']:,.1f} | {row[name]['nodes']:,.0f} | {row[name]['ms']:.1f}" for row in (random, rooms)
        )
        + " |"
        for name in SOLVERS
    ]


def bug_rows():
    rows = [
        f"| {s['seed']} | {s['solvable']} | {s['shipped_longer_than_shortest']} | {s['shipped_worst_extra_steps']} "
        f"| {s['shipped_mean_extra_steps']:.2f} | {s['cell_units_longer_than_shortest']} |"
        for s in BUG["random_grids"]
    ]
    a = BUG["all_seeds"]
    return rows + [
        f"| **All** | **{a['solvable']:,}** | **{a['shipped_longer_than_shortest']:,} ({a['shipped_longer_percent']}%)** "
        f"| **{a['shipped_worst_extra_steps']}** | | **{a['cell_units_longer_than_shortest']}** |"
    ]


def test_readme_benchmark_table():
    assert "\n".join(benchmark_rows()) in README


def test_readme_benchmark_claims():
    pairs = [(g["solvers"]["astar"], g["solvers"]["dijkstra"]) for g in GROUPS]
    fewer = sum(a["nodes"] < d["nodes"] for a, d in pairs)
    slower = sum(a["ms"] > d["ms"] for a, d in pairs)
    assert fewer == len(pairs)
    assert f"in all {len(pairs)} groups measured, but took longer in {slower} of them" in README


def test_readme_bug_claims():
    a, maze = BUG["all_seeds"], BUG["built_in_maze"]
    longer, solvable = a["shipped_longer_than_shortest"], a["solvable"]
    assert f"**{longer:,} of {solvable:,}** solvable random grids (**{a['shipped_longer_percent']}%**)" in README
    assert a["cell_units_longer_than_shortest"] == 0 and f"shortest on all {solvable:,}" in README
    assert maze["a_star_shipped"]["steps"] == maze["bfs"]["steps"] == 69
    assert "returns 69 steps" in CASE


def test_readme_gif_caption():
    made = weighted_rooms(41, 31, 1)
    bfs, dfs, astar, dijkstra = (SOLVERS[n](made.grid, made.start, made.goal) for n in ("bfs", "dfs", "astar", "dijkstra"))
    assert bfs.cost > 2 * astar.cost and astar.cost == dijkstra.cost
    assert bfs.steps < min(dfs.steps, astar.steps, dijkstra.steps)
    assert 0.45 < astar.expanded / dijkstra.expanded < 0.55


def test_case_study_table():
    assert "\n".join(bug_rows()) in CASE


def test_case_study_grid():
    assert EXAMPLE["shortest"] == EXAMPLE["a_star_cell_units"]["steps"] == 6
    assert EXAMPLE["a_star_shipped"]["steps"] == 8
    assert EXAMPLE["a_star_shipped"]["path_xy"] == "00 01 02 12 22 21 31 41 42"
    assert EXAMPLE["a_star_shipped"]["expanded"] == 9  # straight down that path, nothing else

    drawn = re.search(r"```\n(S\.#.*?)```", CASE, re.S).group(1).splitlines()
    marked = [list(line[:5]) for line in drawn[:3]]
    marked[0][0], marked[2][4] = ".", "."
    assert ["".join(row) for row in marked] == EXAMPLE["grid"]
    for left, name in [(13, "a_star_shipped"), (33, "a_star_cell_units")]:
        picture = [list(row) for row in EXAMPLE["grid"]]
        for entry in EXAMPLE[name]["path_xy"].split():
            picture[int(entry[1])][int(entry[0])] = "o"
        picture[0][0], picture[2][4] = "S", "G"
        assert [line[left : left + 9].strip() for line in drawn[1:4]] == [" ".join(row) for row in picture]


@pytest.mark.parametrize("name", ["bfs", "astar", "dijkstra"])
def test_v2_solves_the_case_study_grid(name):
    """v1.31's A* takes 8 steps here."""
    grid = Grid.from_text("\n".join(EXAMPLE["grid"]))
    assert SOLVERS[name](grid, (0, 0), (4, 2)).steps == EXAMPLE["shortest"]


@pytest.mark.parametrize("name", ["README.md", "docs/ASTAR_BUG.md"])
def test_local_links(name):
    page = REPO / name
    links = re.findall(r"\]\(([^)#]+)\)", page.read_text(encoding="utf-8"))
    local = [link for link in links if not link.startswith("http")]
    assert local and all((page.parent / link).exists() for link in local), local
