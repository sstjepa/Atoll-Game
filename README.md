<div align="center">

<img src="docs/banner.png" alt="Atoll: a wooden hexagonal board with a finished game, the winning white chain outlined in red" width="100%" />

# Atoll Game

**Link your islands before the computer does.**

A desktop version of the board game Atoll, written in Python. Play against a friend on the same computer,
or against an AI that looks up to five moves ahead.

![Python](https://img.shields.io/badge/Python-3.15-3776AB?logo=python&logoColor=white)
![pygame-ce](https://img.shields.io/badge/pygame--ce-2.5-2E7D32)
![AI](https://img.shields.io/badge/AI-Minimax%20%2B%20alpha--beta-CD483A)

[Features](#features) · [How winning works](#how-winning-works) · [The AI](#the-ai) · [Tech](#tech-stack) · [Getting started](#getting-started) · [Docs](#documentation)

</div>

---

## The game

Twelve islands surround a hexagonal board, half of them black and half white. Players take turns placing one
stone on any empty point. The first to link their own islands far enough around the edge wins, so every stone
that builds your chain can also block your opponent's.

## Features

### 🪵 A board that looks like the real thing

<table>
  <tr>
    <td width="33%"><img src="docs/screenshots/start.png" alt="Start screen with a board preview and the game settings" /></td>
    <td width="33%"><img src="docs/screenshots/game.png" alt="A game against the computer, with the last move marked" /></td>
    <td width="33%"><img src="docs/screenshots/win.png" alt="A finished game with the winning chain outlined in red" /></td>
  </tr>
  <tr>
    <td>Pick the board, opponent and colors. The preview shows the board size you chose.</td>
    <td>A red dot marks the last move, and the panel shows whose turn it is.</td>
    <td>The winning chain is outlined as soon as the game ends.</td>
  </tr>
</table>

### 📐 Four board sizes

<table>
  <tr>
    <td width="25%"><img src="docs/screenshots/board-3.png" alt="Board with side 3" /></td>
    <td width="25%"><img src="docs/screenshots/board-5.png" alt="Board with side 5" /></td>
    <td width="25%"><img src="docs/screenshots/board-7.png" alt="Board with side 7" /></td>
    <td width="25%"><img src="docs/screenshots/board-9.png" alt="Board with side 9" /></td>
  </tr>
  <tr>
    <td><b>Side 3</b>: 19 points, good for learning the rules.</td>
    <td><b>Side 5</b>: 61 points, the default.</td>
    <td><b>Side 7</b>: 127 points, for a longer game.</td>
    <td><b>Side 9</b>: 217 points, the largest board.</td>
  </tr>
</table>

### ✨ Also included

- **Two ways to play:** against another person, or against the computer on four difficulty levels.
- **Your choice of color** and of who plays first.
- **Move preview:** a transparent stone shows where your click will land.
- **Sharp on Retina displays**, and scaled down smoothly on standard ones.

### 🎮 Controls

| Control | Action |
|---|---|
| Left click | Place a stone |
| `C` | Go back to the start screen |
| `R` | Reset the game |
| `Esc` | Exit |

## How winning works

Number the islands from 1 to 12 around the edge. Your chain wins when the islands it links span at least 7 of them:

```
span = 12 - (largest gap between linked islands) + 1
```

| Linked islands | Largest gap | Span | Result |
|---|---|---|---|
| 1 and 3 | 10 | 3 | Too close together |
| 1 and 5 | 8 | 5 | Still not enough |
| 1 and 7 | 6 | 7 | **Win:** opposite sides of the board |
| 1, 5 and 9 | 4 | 9 | **Win:** three islands around the board |

## The AI

The computer uses Minimax with alpha-beta pruning. It searches one move deeper at a time and stops at the depth
or time limit of the chosen difficulty.

| Difficulty | Search depth | Time limit |
|---|---|---|
| Easy | 2 | 1 s |
| Medium | 3 | 2 s |
| Hard | 4 | 3 s |
| Very hard | 5 | 5 s |

To search faster, it also uses:

- **Transposition table** with Zobrist hashing, so the same position is not searched twice
- **Move ordering** with killer moves and the history heuristic
- **Aspiration windows** around the score from the previous depth

Positions are scored mainly by how close each player is to a winning link, then by linked islands, blocking and
control of the center.

> **Note:** the time limit is checked before each new depth, not during it. A move can take longer than the limit,
> especially on Very hard or on larger boards.

## Tech stack

| Area | Choice |
|---|---|
| Language | Python 3.15 |
| Window and graphics | [pygame-ce](https://pyga.me/) |
| Board | Drawn entirely in code, with no image files |
| AI | Minimax written from scratch, standard library only |

```
main.py         entry point
menu.py         start screen with the game settings
gui.py          game screen and input
board_view.py   drawing of the wooden board and stones
display.py      high-resolution window and fonts
game.py         board, moves and win detection
ai.py           search and position evaluation
enums.py        players, game modes and difficulty levels
constants.py    dimensions, drawing scale and colors
```

## Getting started

**You need** Python 3.15.

```bash
git clone https://github.com/sstjepa/Atoll-Game.git
cd Atoll-Game
python3.15 -m venv .venv    # Windows: py -3.15 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install pygame-ce
python main.py
```

If you already have `pygame` in the same environment, run `pip uninstall pygame` first. The two packages conflict.

## Documentation

The project reports are in Serbian.

| Doc | What's inside |
|---|---|
| [Phase 2 report](Zadatak%202%20izvestaj.MD) | Game logic, win detection and the first interface |
| [Phase 3 report](Zadatak%20III.pdf) | Minimax, the scoring function and search optimizations |

## Credits

Built by [**sstjepa**](https://github.com/sstjepa) as a university project for an Artificial Intelligence course.

- Game: Atoll by Mark Steere ([official rules](https://www.marksteeregames.com/Atoll_rules.pdf))
