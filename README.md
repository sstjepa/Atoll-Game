# Atoll Game

A Python implementation of the board game Atoll, played on a hexagonal board. Play against another person on the same computer, or against an AI that uses Minimax with alpha-beta pruning.

## Rules

- The board is surrounded by 12 islands, alternating between **GREEN (X)** and **RED (O)**.
- Players take turns placing one stone on any empty field.
- You win by linking your own islands with an unbroken chain of your stones. The linked islands must span at least 7 of the 12 islands around the edge, counting both ends.

## Getting started

Requires Python 3.15. The window and graphics use [pygame-ce](https://pyga.me/).

```bash
git clone https://github.com/sstjepa/Atoll-Game.git
cd Atoll-Game
python3.15 -m venv .venv    # Windows: py -3.15 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install pygame-ce
python main.py
```

If you already have `pygame` in the same environment, run `pip uninstall pygame` first. The two packages conflict.

## How to play

Choose the settings on the start screen, then click **Start game** or press `Enter`:

1. **Board size:** 3, 5, 7 or 9 fields per side (default 5)
2. **Game mode:** human vs human, or human vs computer
3. **Starting player:** GREEN or RED
4. **Your color and the AI difficulty**, when playing against the computer

| Control | Action |
|---|---|
| Left click | Place a stone |
| `R` | Reset the game |
| `Esc` | Quit |

## AI

| Difficulty | Search depth | Time limit |
|---|---|---|
| Easy | 2 | 1 s |
| Medium | 3 | 2 s |
| Hard | 4 | 3 s |
| Very hard | 5 | 5 s |

The time limit is checked before each new depth, not during it, so a move can take longer than the limit, especially on Very hard or on larger boards.

The search combines:

- Minimax with alpha-beta pruning
- Iterative deepening with aspiration windows
- A transposition table with Zobrist hashing
- Move ordering using killer moves and the history heuristic

Positions are scored mainly by how close each player is to a winning connection, then by factors such as linked islands, blocking and control of the center.

## Project structure

| File | Contents |
|---|---|
| `main.py` | Entry point |
| `menu.py` | Start screen with the game settings |
| `game.py` | Board, moves and win detection |
| `ai.py` | Search and position evaluation |
| `gui.py` | Board drawing and input |
| `display.py` | High-resolution (Retina) window |
| `enums.py` | Players, game modes and difficulty levels |
| `constants.py` | Dimensions, drawing scale and colors |

## Documentation

Project reports, in Serbian:

- [Phase 2: game logic and GUI](Zadatak%202%20izvestaj.MD)
- [Phase 3: Minimax with alpha-beta pruning](Zadatak%20III.pdf)
