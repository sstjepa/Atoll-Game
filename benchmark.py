# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT
"""Speed of the AI search, the draw loop and startup.

python benchmark.py --save before.json                          measure and save
python benchmark.py --save after.json --compare before.json     measure and compare with a saved run

Every search has a fixed depth and position, so two versions with the same playing strength must
return the same move, score and node count. A comparison fails if they differ.
"""
import argparse
import contextlib
import io
import json
import os
import random
import statistics
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from atoll.ai import AtollAI
from atoll.board_view import BoardView
from atoll.display import Display
from atoll.game import AtollGame
from atoll.gui import AtollGUI
from atoll.menu import SetupMenu

# Board side, stones already placed, search depth
SEARCHES = [(3, 0, 5), (5, 0, 4), (5, 16, 5), (7, 0, 3), (7, 30, 4), (9, 0, 3), (9, 60, 3)]
IDLE_SECONDS = 2


def make_position(size: int, stones: int) -> AtollGame:
    """Position after `stones` random moves without a winner, the same on every run."""
    for seed in range(1000):
        rng = random.Random(seed)
        game = AtollGame(size)
        for _ in range(stones):
            game.make_move(*rng.choice(sorted(game.get_available_moves())))
        if not game.game_over:
            return game
    raise ValueError("No position without a winner")


def run_search(size: int, stones: int, depth: int) -> dict:
    ai = AtollAI(make_position(size, stones))
    output = io.StringIO()
    start = time.perf_counter()
    with contextlib.redirect_stdout(output):
        move = ai.get_best_move(depth, time_limit=float("inf"))
    seconds = time.perf_counter() - start
    score = output.getvalue().split("score: ")[1].split(" ")[0]
    return {"seconds": seconds, "result": [list(move), score, ai.nodes_searched]}


def timed(function) -> dict:
    start = time.perf_counter()
    function()
    return {"seconds": time.perf_counter() - start}


def run_idle_loop(display: Display) -> dict:
    """CPU time per second of an open game in which nothing happens."""
    gui = AtollGUI(make_position(9, 60), display)
    pygame.event.clear()
    pygame.time.set_timer(pygame.QUIT, IDLE_SECONDS * 1000, loops=1)
    wall, cpu = time.perf_counter(), time.process_time()
    with contextlib.suppress(SystemExit):
        gui.run()
    return {"seconds": (time.process_time() - cpu) / (time.perf_counter() - wall)}


def best_of(repeats: int, function) -> dict:
    runs = [function() for _ in range(repeats)]
    best = min(runs, key=lambda run: run["seconds"])
    return best | {"median": statistics.median(run["seconds"] for run in runs)}


def measure(repeats: int) -> dict:
    results = {}

    def record(name: str, function, runs: int = repeats):
        results[name] = best_of(runs, function)
        print(f"{name:<34}{results[name]['seconds'] * 1000:>12.2f} ms", flush=True)

    for size, stones, depth in SEARCHES:
        record(f"search: side {size}, {stones} stones, depth {depth}", lambda: run_search(size, stones, depth))

    record("startup: window and first menu", lambda: timed(lambda: SetupMenu(Display()).draw()), 1)
    display = Display()
    menu = SetupMenu(display)
    record("startup: board image, side 9", lambda: timed(lambda: BoardView(AtollGame(9))))
    menu.draw()
    record("startup: from menu to game", lambda: timed(lambda: AtollGUI(AtollGame(5), display)))

    gui = AtollGUI(make_position(9, 60), display)
    record("draw: one game frame, side 9", lambda: timed(gui.draw_board), repeats * 20)
    menu.draw()
    record("draw: one menu frame", lambda: timed(menu.draw), repeats * 20)
    record("draw: CPU per idle second", lambda: run_idle_loop(display), 1)
    return results


def compare(before: dict, after: dict) -> bool:
    print(f"\n{'':<34}{'before':>12}{'after':>12}{'speedup':>10}")
    same = True
    for name, old in before.items():
        new = after[name]
        note = ""
        if old.get("result") != new.get("result"):
            same = False
            note = f"  DIFFERENT RESULT: {old['result']} -> {new['result']}"
        print(f"{name:<34}{old['seconds'] * 1000:>9.2f} ms{new['seconds'] * 1000:>9.2f} ms"
              f"{old['seconds'] / new['seconds']:>9.1f}x{note}")
    return same


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", metavar="FILE")
    parser.add_argument("--compare", metavar="FILE")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()

    results = measure(args.repeats)
    if args.save:
        with open(args.save, "w") as file:
            json.dump(results, file, indent=2)
    if args.compare:
        with open(args.compare) as file:
            if not compare(json.load(file), results):
                sys.exit("The AI does not play the same as before")


if __name__ == "__main__":
    main()
