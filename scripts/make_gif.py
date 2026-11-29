"""Make docs/solvers.gif: the four solvers side by side on one map.

    pip install -e ".[docs]"
    python scripts/make_gif.py

Every solver replays at the same number of cells per frame. Times are left out,
so the picture is the same on every machine.
"""

import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

from maze_solver.playback import NAMES  # noqa: E402
from maze_solver.viewer import BACKGROUND, TEXT, Viewer  # noqa: E402

OUTPUT = REPO / "docs" / "solvers.gif"
KIND, SIZE, SEED = "rooms", (41, 31), 1
CELL, CAPTION, GAP = 9, 26, 10
CELLS_PER_FRAME = 14
FRAME_MS, HOLD_MS = 60, 4000


def caption(playback):
    result = playback.result
    if not playback.finished:
        return f"{NAMES[playback.solver]}: {len(playback.shown)} nodes"
    return f"{NAMES[playback.solver]}: cost {result.cost:g}, {result.steps} steps, {result.expanded} nodes"


def make_viewers():
    viewers = []
    for solver in NAMES:
        viewer = Viewer(KIND, SIZE, SEED)
        viewer.solve(solver)
        viewer.cell, viewer.left = CELL, 0
        viewer.screen = pygame.Surface((SIZE[0] * CELL, SIZE[1] * CELL))  # the map, without the panel
        viewers.append(viewer)
    return viewers


def draw(viewers, font):
    width, height = SIZE[0] * CELL, SIZE[1] * CELL + CAPTION
    picture = pygame.Surface((2 * width + 3 * GAP, 2 * height + 3 * GAP))
    picture.fill(BACKGROUND)
    for number, viewer in enumerate(viewers):
        x = GAP + (number % 2) * (width + GAP)
        y = GAP + (number // 2) * (height + GAP)
        viewer.draw()
        picture.blit(font.render(caption(viewer.playback), True, TEXT), (x, y + 4))
        picture.blit(viewer.screen, (x, y + CAPTION))
    return Image.frombytes("RGB", picture.get_size(), pygame.image.tobytes(picture, "RGB"))


def main():
    viewers = make_viewers()
    font = pygame.font.Font(None, 24)
    frames = [draw(viewers, font)]
    while not all(viewer.playback.finished for viewer in viewers):
        for viewer in viewers:
            viewer.playback.advance(CELLS_PER_FRAME)
        frames.append(draw(viewers, font))

    palette = frames[-1].quantize(128, dither=Image.Dither.NONE)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    durations = [FRAME_MS] * (len(frames) - 1) + [HOLD_MS]
    OUTPUT.parent.mkdir(exist_ok=True)
    frames[0].save(OUTPUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    print(f"Saved {OUTPUT.name}: {len(frames)} frames, {OUTPUT.stat().st_size // 1024} KB")
    for viewer in viewers:
        print(caption(viewer.playback))


if __name__ == "__main__":
    main()
