import pygame

from constants import (
    SCALE,
    WINDOW_WIDTH, WINDOW_HEIGHT, BLACK, WHITE, LIGHT_GRAY, DARK_GRAY, DISABLED_GRAY,
    GREEN, RED, CREAM, PURPLE, DARK_PURPLE
)
from display import Display, to_canvas
from enums import Player, GameMode, AIDifficulty
from game import AtollGame

FORM_WIDTH = 720 * SCALE
FORM_LEFT = (WINDOW_WIDTH - FORM_WIDTH) // 2
FORM_TOP = 150 * SCALE
ROW_HEIGHT = 130 * SCALE
OPTION_HEIGHT = 56 * SCALE
OPTION_GAP = 12 * SCALE
CORNER_RADIUS = 8 * SCALE

PLAYER_OPTIONS = [(Player.GREEN, "Green (X)"), (Player.RED, "Red (O)")]

FIELDS = [
    ("board_size", "Board side length", [(n, str(n)) for n in (3, 5, 7, 9)]),
    ("game_mode", "Game mode", [(GameMode.HUMAN_VS_HUMAN, "Human vs human"),
                               (GameMode.HUMAN_VS_COMPUTER, "Human vs computer")]),
    ("starting_player", "Who plays first", PLAYER_OPTIONS),
    ("human_player", "You play as", PLAYER_OPTIONS),
    ("ai_difficulty", "Computer difficulty", [(d, d.display_name) for d in AIDifficulty]),
]

COMPUTER_ONLY_FIELDS = {"human_player", "ai_difficulty"}


class SetupMenu:

    def __init__(self, display: Display):
        self.display = display
        self.screen = display.canvas
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.Font(None, 64 * SCALE)
        self.font = pygame.font.Font(None, 30 * SCALE)
        self.small_font = pygame.font.Font(None, 22 * SCALE)

        self.choices = {
            "board_size": 5,
            "game_mode": GameMode.HUMAN_VS_HUMAN,
            "starting_player": Player.GREEN,
            "human_player": Player.GREEN,
            "ai_difficulty": AIDifficulty.MEDIUM,
        }

        self.option_rects = {}
        for row, (key, _, options) in enumerate(FIELDS):
            width = (FORM_WIDTH - OPTION_GAP * (len(options) - 1)) // len(options)
            y = FORM_TOP + row * ROW_HEIGHT + 34 * SCALE
            for i, (value, _) in enumerate(options):
                x = FORM_LEFT + i * (width + OPTION_GAP)
                self.option_rects[(key, value)] = pygame.Rect(x, y, width, OPTION_HEIGHT)

        # Below the board, so a double click on the button does not play a move
        self.start_rect = pygame.Rect(FORM_LEFT, 840 * SCALE, FORM_WIDTH, 60 * SCALE)

    def _is_enabled(self, key: str) -> bool:
        return key not in COMPUTER_ONLY_FIELDS or self.choices["game_mode"] == GameMode.HUMAN_VS_COMPUTER

    def _draw_option(self, key: str, value, text: str, mouse_pos):
        rect = self.option_rects[(key, value)]
        enabled = self._is_enabled(key)
        selected = enabled and self.choices[key] == value

        if selected:
            fill, border, text_color = PURPLE, PURPLE, WHITE
        elif not enabled:
            fill, border, text_color = CREAM, LIGHT_GRAY, DISABLED_GRAY
        else:
            fill = LIGHT_GRAY if rect.collidepoint(mouse_pos) else WHITE
            border, text_color = DARK_GRAY, BLACK

        pygame.draw.rect(self.screen, fill, rect, border_radius=CORNER_RADIUS)
        pygame.draw.rect(self.screen, border, rect, SCALE, border_radius=CORNER_RADIUS)

        label = self.font.render(text, True, text_color)
        label_rect = label.get_rect(center=rect.center)

        if isinstance(value, Player):
            label_rect.x += 16 * SCALE
            stone_center = (label_rect.left - 22 * SCALE, rect.centery)
            stone_color = GREEN if value == Player.GREEN else RED
            if selected:
                pygame.draw.aacircle(self.screen, WHITE, stone_center, 13 * SCALE)
            pygame.draw.aacircle(self.screen, stone_color if enabled else LIGHT_GRAY, stone_center, 11 * SCALE)

        self.screen.blit(label, label_rect)

    def draw(self):
        mouse_pos = to_canvas(pygame.mouse.get_pos())
        self.screen.fill(CREAM)

        title = self.title_font.render("ATOLL GAME", True, PURPLE)
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 80 * SCALE)))

        for row, (key, text, options) in enumerate(FIELDS):
            color = BLACK if self._is_enabled(key) else DISABLED_GRAY
            self.screen.blit(self.font.render(text, True, color), (FORM_LEFT, FORM_TOP + row * ROW_HEIGHT))
            for value, option_text in options:
                self._draw_option(key, value, option_text, mouse_pos)

        start_color = DARK_PURPLE if self.start_rect.collidepoint(mouse_pos) else PURPLE
        pygame.draw.rect(self.screen, start_color, self.start_rect, border_radius=CORNER_RADIUS)
        start = self.font.render("Start game", True, WHITE)
        self.screen.blit(start, start.get_rect(center=self.start_rect.center))

        hint = self.small_font.render("ENTER - Start | ESC - Exit", True, DARK_GRAY)
        self.screen.blit(hint, hint.get_rect(center=(WINDOW_WIDTH // 2, 923 * SCALE)))

        self.display.present()

    def _select_option(self, pos):
        for (key, value), rect in self.option_rects.items():
            if self._is_enabled(key) and rect.collidepoint(pos):
                self.choices[key] = value
                return

    def _create_game(self) -> AtollGame:
        game = AtollGame(self.choices["board_size"])
        game.game_mode = self.choices["game_mode"]
        game.current_player = self.choices["starting_player"]
        game.human_player = self.choices["human_player"]
        game.ai_difficulty = self.choices["ai_difficulty"]
        return game

    def run(self) -> AtollGame | None:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return None
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return None
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        return self._create_game()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pos = to_canvas(event.pos)
                    if self.start_rect.collidepoint(pos):
                        return self._create_game()
                    self._select_option(pos)

            self.draw()
            self.clock.tick(60)
