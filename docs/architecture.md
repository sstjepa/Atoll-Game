# Architecture

How the game is built. To set up, run and change it, see [Development](development.md).

## Modules

```mermaid
flowchart TD
    main[main.py] --> menu & gui
    gui --> menu & ai & board_view
    menu --> board_view
    board_view --> display & game
    ai -.reads.-> game
```

| Module | Responsibility |
|---|---|
| `main.py` | Opens the window, shows the start screen, then the game |
| `atoll/menu.py` | Start screen. Returns a configured `AtollGame`, or `None` when the user exits |
| `atoll/gui.py` | Game screen: input, side panel, and the computer's turn |
| `atoll/board_view.py` | Draws the board and the stones. Turns a point on the screen into a field |
| `atoll/display.py` | The window, scaling, fonts and the mouse cursor |
| `atoll/game.py` | Rules: board, moves and win detection. Knows nothing about drawing |
| `atoll/ai.py` | Search and position evaluation |
| `atoll/enums.py` | Players, game modes and difficulty levels |
| `atoll/constants.py` | Dimensions and colors |

`game.py` and `ai.py` do not import pygame, so they also work without a window, for example in a script that plays
games to train a model.

## Board

Fields use axial coordinates `(q, r)`, with `(0, 0)` in the middle. `q` grows to the right and `r` grows downwards.
The six neighbors of a field are at `(1, 0)`, `(0, 1)`, `(-1, 1)`, `(-1, 0)`, `(0, -1)` and `(1, -1)`.

For a board with side `n`:

- **Playable fields** are those with `|q|`, `|r|` and `|q + r|` up to `n - 1`.
- **Islands** lie on the ring just outside them, without its six corners. There are always 12, in alternating colors,
  numbered clockwise from the top. Each has `(n - 1) / 2` stones, which is why `n` must be odd.

| Side | Playable fields | Stones per island |
|---:|---:|---:|
| 3 | 19 | 1 |
| 5 | 61 | 2 |
| 7 | 127 | 3 |
| 9 | 217 | 4 |

`AtollGame.board` maps every field, islands included, to a `Player`.

## Win detection

After each move, `check_victory` does the following:

1. `get_connected_components` groups the player's connected stones.
2. For each group, it collects the islands the group touches.
3. `links_enough_islands` finds the largest gap between those islands around the ring. The group wins when
   `12 - largest gap + 1` is at least 7.

## Drawing

Everything is drawn on a canvas of 2400 × 1720 pixels, two for each window point. `Display.present` copies it to the
window and scales it down if the screen is smaller or not Retina. `Display.to_canvas` does the opposite for the mouse.

- **Board image:** the wood, frame, grid and islands are drawn once for each board size and kept by `get_board_view`.
  A frame only adds the stones, so it takes about 2 ms.
- **When it draws:** only when `needs_draw` is set, which happens after an event and during an animation.
- **Animations** depend only on the time since the last move. They change nothing in the game, so input works while
  they run.

## The computer's turn

The search runs in its own thread, so the window keeps responding.

```mermaid
sequenceDiagram
    participant W as Main thread
    participant S as Search thread
    W->>S: start with the current game and AI
    Note over W: draws and handles input
    S->>S: get_best_move
    S-->>W: AI_MOVE event with the game and the move
    W->>W: plays the move if it is still the same game
```

- The search reads the board once, at the start, and then works on its own copy.
- **Reset**, **Change** and **Exit** set `ai.cancelled`, and the search stops with `SearchCancelled`.
- A move for a game that is no longer open is ignored.

## AI

`AtollAI.get_best_move` runs Minimax with alpha-beta pruning. It searches depth 1, then 2, and so on, until it reaches
the depth or the time limit of the difficulty level, or finds a win.

### Position during the search

The fields are numbered from 0, so the search can use lists and bit masks. For each player it keeps the chains of
connected stones: which fields are next to each chain, which islands it links and how long it is. A new stone joins only
the chains it touches, and undoing a move puts the previous state back.

### Fewer positions to search

- **Transposition table:** results are stored under a Zobrist hash of the position, so the same position reached in a
  different order is not searched again.
- **Move ordering:** good moves first, so more branches are cut off. The order is the best move from the table (+100,000),
  the last two moves that caused a cutoff at the same depth (+50,000), then the history of cutoffs and closeness to
  the center and the islands.
- **Aspiration window:** each depth first searches scores within 50 points of the previous one, and searches again
  without limits if the result is outside.

### Score

A win is worth `10000 + remaining depth`, so a quicker win scores higher. Other positions get the player's points minus
the opponent's:

| What | Points |
|---|---:|
| Best span `s` between two linked islands (win at 7) | 300 s + 200 s² |
| Each stone in the longest chain | 10 |
| Each separate chain, not counting bare islands | 5 |
| Each stone | 5 |
| Stone next to an own island | 15 |
| Stone next to an opponent's island (a block) | 20 |
| Stone `d` steps from the center, up to 5 | 8 (5 - d) |

The player also gets 25 points for each additional chain of the opponent, because a split opponent is weaker. Here bare
islands count as chains.

The [phase 3 report](reports/phase-3.pdf) also lists 50 points for each connected island. That part was always 0, since
both players have six islands from the start, so it was left out.
