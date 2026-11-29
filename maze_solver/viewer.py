"""Watch any solver on any map: python -m maze_solver.viewer"""

import argparse
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

try:
    import pygame
except ModuleNotFoundError as error:
    raise SystemExit('The viewer needs pygame-ce: pip install -e ".[viewer]"') from error

from .grid import Cell, Grid
from .maps import Map, looped_maze, original_maze, random_obstacles, weighted_rooms
from .playback import NAMES, Playback
from .solvers import SOLVERS

MAPS = {
    "looped": looped_maze,
    "random": random_obstacles,
    "rooms": weighted_rooms,
    "original": lambda width, height, seed: original_maze(),
}
KEYS = {pygame.K_1: "bfs", pygame.K_2: "dfs", pygame.K_3: "astar", pygame.K_4: "dijkstra"}
HELP = (
    "1 BFS   2 DFS   3 A*   4 Dijkstra   Space skip to the end",
    "M next map   N next seed   X diagonals   Click a cell: wall on/off   Esc quit",
)

PANEL = 108
SCREEN_SIZE = (1100, 660)  # the largest map area
MIN_WIDTH = 620  # so that the help text fits

WALL = (38, 42, 54)
BACKGROUND = (24, 26, 34)
TEXT = (235, 236, 240)
DIM_TEXT = (160, 165, 178)
GROUND = {1: (240, 238, 232), 2: (222, 211, 188), 3: (203, 184, 148), 5: (172, 146, 104), 9: (130, 102, 66)}
EXPANDED = (86, 156, 214)
PATH = (214, 40, 57)
START = (36, 150, 83)
GOAL = (148, 60, 190)


class Viewer:
    def __init__(self, kind="looped", size=(41, 31), seed=1, diagonal=False, speed=300):
        self.kind = kind
        self.size = size
        self.seed = seed
        self.diagonal = diagonal
        self.speed = speed  # expanded cells per second, the same for every solver
        self.playback: Playback | None = None
        self.running = True
        pygame.display.init()  # not pygame.init(), which also starts sound and joysticks
        pygame.font.init()
        pygame.display.set_caption("Maze Solver")
        self.font = pygame.font.Font(None, 24)
        self.small = pygame.font.Font(None, 20)
        self.load()

    def load(self) -> None:
        self.map = MAPS[self.kind](*self.size, self.seed)
        self.playback = None
        grid = self.map.grid
        self.cell = min(SCREEN_SIZE[0] // grid.width, SCREEN_SIZE[1] // grid.height)
        window = (max(MIN_WIDTH, grid.width * self.cell), grid.height * self.cell + PANEL)
        self.left = (window[0] - grid.width * self.cell) // 2
        self.screen = pygame.display.set_mode(window)

    def solve(self, solver: str) -> None:
        self.playback = Playback(self.map, solver, self.diagonal)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.toggle_wall(self.cell_at(event.pos))
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.running = False
            elif event.key in KEYS:
                self.solve(KEYS[event.key])
            elif event.key == pygame.K_SPACE and self.playback:
                self.playback.skip()
            elif event.key == pygame.K_m:
                kinds = list(MAPS)
                self.kind = kinds[(kinds.index(self.kind) + 1) % len(kinds)]
                self.load()
            elif event.key == pygame.K_n:
                self.seed += 1
                self.load()
            elif event.key == pygame.K_x:
                self.diagonal = not self.diagonal
                self.playback = None  # the old result was for the other move rule

    def cell_at(self, position: tuple[int, int]) -> Cell:
        return ((position[0] - self.left) // self.cell, position[1] // self.cell)

    def toggle_wall(self, cell: Cell) -> None:
        grid = self.map.grid
        if not grid.in_bounds(cell) or cell in (self.map.start, self.map.goal):
            return
        changed = Grid(grid.width, grid.height, grid.walls ^ {cell}, grid.terrain)
        name = self.map.name.removesuffix(" (edited)") + " (edited)"
        self.map = Map(name, changed, self.map.start, self.map.goal)
        self.playback = None  # the old result was for the old map

    def update(self, seconds: float) -> None:
        if self.playback:
            self.playback.advance(self.speed * seconds)

    @property
    def status(self) -> str:
        return self.playback.status if self.playback else "Choose a solver"

    def rect(self, cell: Cell) -> pygame.Rect:
        x, y = cell
        return pygame.Rect(self.left + x * self.cell, y * self.cell, self.cell, self.cell)

    def centre(self, cell: Cell) -> tuple[int, int]:
        return self.rect(cell).center

    def draw(self) -> None:
        grid = self.map.grid
        self.screen.fill(BACKGROUND)
        area = pygame.Rect(self.left, 0, grid.width * self.cell, grid.height * self.cell)
        self.screen.fill(WALL, area)
        for cell in grid.cells():
            self.screen.fill(GROUND[grid.entry_cost(cell)], self.rect(cell))

        if self.playback:
            for cell in self.playback.shown:  # tinted, so the ground cost still shows
                ground = pygame.Color(GROUND[grid.entry_cost(cell)])
                self.screen.fill(ground.lerp(EXPANDED, 0.55), self.rect(cell))
            if len(self.playback.path) > 1:
                points = [self.centre(cell) for cell in self.playback.path]
                width = max(2, self.cell // 4)
                pygame.draw.lines(self.screen, PATH, False, points, width)

        for cell, colour in ((self.map.start, START), (self.map.goal, GOAL)):
            pygame.draw.circle(self.screen, colour, self.centre(cell), max(3, self.cell * 2 // 5))

        moves = "8 directions" if self.diagonal else "4 directions"
        lines = [
            (self.font, TEXT, self.status),
            (self.small, DIM_TEXT, f"{self.map.name}   {moves}"),
            *((self.small, DIM_TEXT, text) for text in HELP),
        ]
        y = area.bottom + 10
        for font, colour, text in lines:
            self.screen.blit(font.render(text, True, colour), (12, y))
            y += 24

    def run(self) -> None:
        clock = pygame.time.Clock()
        try:
            while self.running:
                seconds = clock.tick(60) / 1000
                for event in pygame.event.get():
                    self.handle(event)
                self.update(seconds)
                self.draw()
                pygame.display.flip()
        finally:
            pygame.quit()


def map_size(text: str) -> tuple[int, int]:
    """Sizes that suit every map type, since M switches between them."""
    try:
        width, height = (int(part) for part in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, such as 41x31") from None
    if not (7 <= width <= 99 and 7 <= height <= 71 and width % 2 and height % 2):
        raise argparse.ArgumentTypeError("use odd numbers from 7x7 to 99x71")
    return width, height


def cells_per_second(text: str) -> float:
    value = float(text)
    if not 0 < value < float("inf"):
        raise argparse.ArgumentTypeError("must be above 0")
    return value


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m maze_solver.viewer", description="Watch a solver.")
    parser.add_argument("--map", choices=list(MAPS), default="looped")
    parser.add_argument("--solver", choices=list(SOLVERS), help=f"start with one of {', '.join(NAMES.values())}")
    parser.add_argument("--size", type=map_size, default=(41, 31), help="odd WIDTHxHEIGHT (default 41x31)")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--diagonal", action="store_true", help="allow 8 directions")
    parser.add_argument("--speed", type=cells_per_second, default=300, help="cells per second (default 300)")
    options = parser.parse_args(arguments)

    viewer = Viewer(options.map, options.size, options.seed, options.diagonal, options.speed)
    if options.solver:
        viewer.solve(options.solver)
    viewer.run()


if __name__ == "__main__":
    main()
