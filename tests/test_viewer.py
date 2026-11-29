"""The viewer, run without a screen."""

import os
import subprocess
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import pytest

from maze_solver import Grid
from maze_solver.maps import Map, looped_maze, weighted_rooms
from maze_solver.playback import Playback
from maze_solver.solvers import SOLVERS
from maze_solver.viewer import HELP, MAPS, PATH, Viewer, main

every_solver = pytest.mark.parametrize("name", list(SOLVERS))

BLOCKED = Map("blocked", Grid.from_text("..#.\n..#.\n..#."), (0, 0), (3, 2))


@pytest.fixture
def viewer():
    made = Viewer(size=(15, 11), speed=100)
    yield made
    pygame.quit()


def press(viewer, key):
    viewer.handle(pygame.event.Event(pygame.KEYDOWN, key=key))


def click(viewer, cell):
    viewer.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=viewer.centre(cell)))


def has_path_line(viewer):
    """The path colour on screen at the middle of every inner path cell."""
    viewer.draw()
    path = SOLVERS[viewer.playback.solver](
        viewer.map.grid, viewer.map.start, viewer.map.goal, viewer.diagonal
    ).path
    return all(viewer.screen.get_at(viewer.centre(cell))[:3] == PATH for cell in path[1:-1])


# Playback


@every_solver
@pytest.mark.parametrize("diagonal", [False, True], ids=["4dir", "8dir"])
def test_replay_matches_the_solver(name, diagonal):
    made = weighted_rooms(21, 15, 1)
    expected = SOLVERS[name](made.grid, made.start, made.goal, diagonal)
    play = Playback(made, name, diagonal)
    assert play.result == expected
    assert len(play.expanded) == expected.expanded
    assert play.seconds > 0


def test_replay_advances_at_the_given_rate():
    play = Playback(looped_maze(15, 11, 1), "bfs")
    assert play.shown == [] and not play.finished and play.path == ()
    play.advance(0.5)
    assert play.shown == []
    play.advance(0.5)
    assert play.shown == play.expanded[:1]
    play.advance(9)
    assert play.shown == play.expanded[:10] and not play.finished and play.path == ()
    play.advance(10_000)
    assert play.shown == play.expanded and play.finished and play.path == play.result.path


def test_status_has_steps_cost_nodes_and_time():
    play = Playback(Map("slow", Grid.from_text(".9.\n..."), (0, 0), (2, 0)), "astar")
    play.seconds = 0.00123
    assert play.status == "A*: searching, 0 nodes"
    play.skip()
    assert play.status == f"A*: 4 steps   cost 4   {play.result.expanded} nodes   1.23 ms"
    diagonal = Playback(Map("open", Grid(2, 2), (0, 0), (1, 1)), "astar", diagonal=True)
    diagonal.skip()
    assert "1 steps   cost 1.41 " in diagonal.status


@every_solver
def test_no_path_status(name):
    play = Playback(BLOCKED, name)
    assert "No path" not in play.status, "must not be known before the replay ends"
    play.skip()
    assert "No path" in play.status and "6 nodes" in play.status and " ms" in play.status
    assert play.path == ()


# Window


def test_path_stays_on_screen(viewer):
    press(viewer, pygame.K_3)
    viewer.update(0.05)
    assert not viewer.playback.finished and not has_path_line(viewer)
    viewer.update(60)
    assert has_path_line(viewer)
    status = viewer.status
    for _ in range(300):
        viewer.update(1)
    assert has_path_line(viewer) and viewer.status == status
    assert "steps" in status and "cost" in status and "nodes" in status and "ms" in status


def test_status_is_drawn(viewer):
    """The status line on screen changes when the result does."""

    def panel():
        viewer.draw()
        top = viewer.map.grid.height * viewer.cell
        return pygame.image.tobytes(viewer.screen.subsurface((0, top, viewer.screen.get_width(), 32)), "RGB")

    waiting = panel()
    press(viewer, pygame.K_1)
    searching = panel()
    press(viewer, pygame.K_SPACE)
    assert len({waiting, searching, panel()}) == 3


@pytest.mark.parametrize(
    "key, name",
    [(pygame.K_1, "bfs"), (pygame.K_2, "dfs"), (pygame.K_3, "astar"), (pygame.K_4, "dijkstra")],
)
def test_every_solver_has_a_key(viewer, key, name):
    press(viewer, key)
    assert viewer.playback.solver == name
    press(viewer, pygame.K_SPACE)
    assert viewer.playback.finished and has_path_line(viewer)


@pytest.mark.parametrize("kind", list(MAPS))
@pytest.mark.parametrize("diagonal", [False, True], ids=["4dir", "8dir"])
def test_every_map_can_be_shown(kind, diagonal):
    viewer = Viewer(kind, (41, 31), 1, diagonal)
    grid = viewer.map.grid
    viewer.solve("dijkstra")
    viewer.playback.skip()
    assert has_path_line(viewer)
    assert viewer.screen.get_height() > grid.height * viewer.cell
    assert viewer.screen.get_width() >= grid.width * viewer.cell
    assert all(viewer.small.size(text)[0] + 12 <= viewer.screen.get_width() for text in HELP)
    pygame.quit()


@pytest.mark.parametrize("size", [(7, 7), (99, 71)])
def test_smallest_and_largest_map(size):
    viewer = Viewer("looped", size)
    viewer.solve("dfs")
    viewer.playback.skip()
    assert has_path_line(viewer)
    assert viewer.font.size(viewer.status)[0] + 12 <= viewer.screen.get_width()
    pygame.quit()


def test_clicks_can_block_the_goal_and_open_it_again(viewer):
    grid, goal = viewer.map.grid, viewer.map.goal
    gaps = [cell for cell, _cost in grid.neighbours(goal)]
    for cell in gaps:
        click(viewer, cell)
    press(viewer, pygame.K_1)
    press(viewer, pygame.K_SPACE)
    viewer.draw()
    assert "No path" in viewer.status
    for cell in gaps:
        click(viewer, cell)
    assert viewer.playback is None, "an old result must not stay on a changed map"
    assert viewer.map.grid.walls == grid.walls
    press(viewer, pygame.K_1)
    press(viewer, pygame.K_SPACE)
    assert has_path_line(viewer)


def test_start_goal_and_outside_cannot_be_walls(viewer):
    before = viewer.map
    click(viewer, viewer.map.start)
    click(viewer, viewer.map.goal)
    viewer.toggle_wall((-1, 0))
    viewer.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, viewer.screen.get_height() - 5)))
    assert viewer.map is before


def test_clicks_on_a_map_narrower_than_the_window():
    viewer = Viewer(size=(7, 71))
    assert viewer.left > 0
    click(viewer, (1, 0))
    viewer.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(viewer.left - 1, 0)))
    assert viewer.map.grid.walls == looped_maze(7, 71, 1).grid.walls ^ {(1, 0)}
    pygame.quit()


def test_walls_keep_their_ground_cost():
    viewer = Viewer("rooms", (15, 15))
    terrain = viewer.map.grid.terrain
    click(viewer, (1, 0))
    assert not viewer.map.grid.is_free((1, 0)) and viewer.map.grid.terrain == terrain
    pygame.quit()


def test_map_seed_and_diagonal_keys_clear_the_result(viewer):
    for key in (pygame.K_m, pygame.K_n, pygame.K_x):
        press(viewer, pygame.K_1)
        assert viewer.playback
        press(viewer, key)
        assert viewer.playback is None and viewer.status == "Choose a solver"
    assert (viewer.kind, viewer.seed, viewer.diagonal) == ("random", 2, True)
    for _ in MAPS:
        press(viewer, pygame.K_m)
        viewer.draw()
    assert viewer.kind == "random"
    press(viewer, pygame.K_2)
    expected = SOLVERS["dfs"](viewer.map.grid, viewer.map.start, viewer.map.goal, True)
    assert viewer.playback.result == expected, "the diagonal setting must reach the solver"


@pytest.mark.parametrize(
    "event",
    [pygame.event.Event(pygame.QUIT), pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)],
    ids=["close", "escape"],
)
def test_closes_during_a_search(viewer, event):
    viewer.speed = 0.001
    press(viewer, pygame.K_1)
    pygame.event.post(event)
    viewer.run()
    assert not viewer.playback.finished
    assert not pygame.display.get_init()


@pytest.mark.parametrize("arguments", [["--size", "6x7"], ["--size", "big"], ["--size", "101x71"], ["--speed", "0"]])
def test_bad_arguments(arguments, capsys):
    with pytest.raises(SystemExit) as stop:
        main(arguments)
    assert stop.value.code == 2


def test_arguments_reach_the_viewer(monkeypatch):
    seen = []
    monkeypatch.setattr(Viewer, "run", lambda viewer: seen.append(viewer))
    main("--map rooms --solver astar --size 15x11 --seed 4 --diagonal --speed 50".split())
    viewer = seen[0]
    assert viewer.map.name == "rooms-15x11-4"
    assert (viewer.diagonal, viewer.speed, viewer.playback.solver) == (True, 50, "astar")
    pygame.quit()


def test_solvers_do_not_need_pygame():
    code = (
        "import sys; sys.modules['pygame'] = None\n"
        "import maze_solver.solvers, maze_solver.maps, maze_solver.playback"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_missing_pygame_says_what_to_install():
    code = "import sys; sys.modules['pygame'] = None\nimport maze_solver.viewer"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert done.returncode != 0 and "pip install" in done.stderr
