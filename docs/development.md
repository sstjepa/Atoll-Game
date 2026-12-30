# Development

## Setup

You need Python 3.15.

```bash
git clone https://github.com/sstjepa/Atoll-Game.git
cd Atoll-Game
python3.15 -m venv .venv    # Windows: py -3.15 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

| Command | What it does |
|---|---|
| `python main.py` | Runs the game and prints every click and AI move in the terminal |
| `python -OO main.py` | Runs the game without that output |
| `python benchmark.py` | Measures the AI, drawing and startup |

Debug output belongs inside `if __debug__:`. Python then removes it when it runs with `-O` or `-OO`.

## Where to change what

| Change | Place |
|---|---|
| Difficulty levels | `AIDifficulty` in `atoll/enums.py`: depth, time limit in seconds, name. The start screen shows new ones by itself, and it has room for six |
| Board sizes | `FIELDS` in `atoll/menu.py` and the check in `AtollGame.__init__`. The side must be odd |
| Rules for winning | `links_enough_islands` and `min_islands_to_win` in `atoll/game.py` |
| How the AI values a position | `_evaluate`, `_calculate_path_score` and `_calculate_stone_values` in `atoll/ai.py` |
| Colors and dimensions | `atoll/constants.py`. The [interface plan](ui-plan.md) lists the contrast each color must keep |
| Keys and buttons | `_handle_keyboard_input` and `BUTTONS` in `atoll/gui.py` |

## Checking a change to the AI

A change that only makes the AI faster must not change how it plays. Save the results before the change and compare
them after it:

```bash
python benchmark.py --save before.json
# make the change
python benchmark.py --save after.json --compare before.json
```

The comparison fails if any move, score or number of searched positions is different. If you changed the evaluation on
purpose, that is expected, and the way to check it is to let the old and the new version play each other.

Run it without `-O`, because it reads the score from the debug output. By default it opens no window. For drawing times
in a real one, set `SDL_VIDEODRIVER` to `cocoa` on macOS or `windows` on Windows.

## Playing games from a script

The rules and the AI work without a window:

```python
from atoll.ai import AtollAI
from atoll.enums import Player
from atoll.game import AtollGame

game = AtollGame(5)
players = {Player.BLACK: AtollAI(game), Player.WHITE: AtollAI(game)}

while not game.game_over:
    move = players[game.current_player].get_best_move(depth=2, time_limit=1)
    game.make_move(*move)

print(f"{game.winner} wins")
```

Give each player its own `AtollAI`. Its table of searched positions holds scores from one player's point of view, so a
shared one can return the opponent's score.

For training, these methods are also useful:

- `evaluate_game(player)`: the score of the current position
- `get_move_evaluation(move, player, depth)`: the score of one move
- `suggest_top_moves(n, depth)`: the best `n` moves with their scores

## Good to know

- **Drawing:** the game draws only when `needs_draw` is set. Set it in any code that changes the picture without an event.
- **Search thread:** set `ai.cancelled = True` before you replace the game or the AI, and do not change the board while
  a search is running.
- **`pygame.init()`:** keep the full call in `atoll/display.py`. Without it `pygame.time.get_ticks()` stays at 0 and the
  animations stop working.
- **Fonts:** they come from the system, so text can be wider on another computer. Leave some room in buttons.
- **License header:** every `.py` file starts with the two copyright lines.
