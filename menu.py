# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import pygame

from constants import (
    SCALE, PANEL_LEFT, PANEL_WIDTH, WHITE, INK, MUTED, DISABLED, BORDER, HOVER
)
from board_view import get_board_view, make_stone, blit_centered
from display import Display, to_canvas, get_font
from enums import Player, GameMode, AIDifficulty
from game import AtollGame

OPTION_HEIGHT = 44 * SCALE
OPTION_GAP = 8 * SCALE
LABEL_HEIGHT = 28 * SCALE
FIELD_GAP = 22 * SCALE
CORNER_RADIUS = 10 * SCALE

PLAYER_OPTIONS = [(Player.BLACK, "Black"), (Player.WHITE, "White")]

# Key, label, options, options per row
FIELDS = [
    ("board_size", "Board side length", [(n, str(n)) for n in (3, 5, 7, 9)], 4),
    ("game_mode", "Opponent", [(GameMode.HUMAN_VS_HUMAN, "Human"),
                               (GameMode.HUMAN_VS_COMPUTER, "Computer")], 2),
    ("starting_player", "Who plays first", PLAYER_OPTIONS, 2),
    ("human_player", "You play as", PLAYER_OPTIONS, 2),
    ("ai_difficulty", "Computer difficulty", [(d, d.display_name) for d in AIDifficulty], 2),
]

COMPUTER_ONLY_FIELDS = {"human_player", "ai_difficulty"}


class SetupMenu:

    def __init__(self, display: Display):
        self.display = display
        self.screen = display.canvas
        self.clock = pygame.time.Clock()
        self.stones = {player: make_stone(player, 9 * SCALE) for player, _ in PLAYER_OPTIONS}

        self.choices = {
            "board_size": 5,
            "game_mode": GameMode.HUMAN_VS_HUMAN,
            "starting_player": Player.BLACK,
            "human_player": Player.BLACK,
            "ai_difficulty": AIDifficulty.MEDIUM,
        }

        self.label_positions = {}
        self.option_rects = {}
        y = 134 * SCALE
        for key, _, options, per_row in FIELDS:
            self.label_positions[key] = y
            y += LABEL_HEIGHT
            width = (PANEL_WIDTH - OPTION_GAP * (per_row - 1)) // per_row
            for i, (value, _) in enumerate(options):
                x = PANEL_LEFT + i % per_row * (width + OPTION_GAP)
                option_y = y + i // per_row * (OPTION_HEIGHT + OPTION_GAP)
                self.option_rects[(key, value)] = pygame.Rect(x, option_y, width, OPTION_HEIGHT)
            y = option_y + OPTION_HEIGHT + FIELD_GAP

        self.start_rect = pygame.Rect(PANEL_LEFT, 748 * SCALE, PANEL_WIDTH, 58 * SCALE)

    def _is_enabled(self, key: str) -> bool:
        return key not in COMPUTER_ONLY_FIELDS or self.choices["game_mode"] == GameMode.HUMAN_VS_COMPUTER

    def _draw_option(self, key: str, value, text: str, mouse_pos):
        rect = self.option_rects[(key, value)]
        enabled = self._is_enabled(key)
        selected = enabled and self.choices[key] == value

        if selected:
            pygame.draw.rect(self.screen, INK, rect, border_radius=CORNER_RADIUS)
        else:
            if enabled:
                fill = HOVER if rect.collidepoint(mouse_pos) else WHITE
                pygame.draw.rect(self.screen, fill, rect, border_radius=CORNER_RADIUS)
            pygame.draw.rect(self.screen, BORDER, rect, SCALE, border_radius=CORNER_RADIUS)

        color = WHITE if selected else INK if enabled else DISABLED
        label = get_font(18 * SCALE).render(text, True, color)
        label_rect = label.get_rect(center=rect.center)
        if isinstance(value, Player) and enabled:
            label_rect.x += 13 * SCALE
            stone_center = (label_rect.left - 19 * SCALE, rect.centery)
            if selected and value == Player.BLACK:
                pygame.draw.aacircle(self.screen, BORDER, stone_center, 11 * SCALE)
            blit_centered(self.screen, self.stones[value], stone_center)
        self.screen.blit(label, label_rect)

    def _draw_preview(self):
        game = AtollGame(self.choices["board_size"])
        get_board_view(game.n).draw(self.screen, game)

    def draw(self):
        mouse_pos = to_canvas(pygame.mouse.get_pos())
        self._draw_preview()

        title = get_font(54 * SCALE, True).render("Atoll", True, INK)
        self.screen.blit(title, (PANEL_LEFT, 44 * SCALE))

        for key, text, options, _ in FIELDS:
            label = get_font(16 * SCALE).render(text, True, MUTED if self._is_enabled(key) else DISABLED)
            self.screen.blit(label, (PANEL_LEFT, self.label_positions[key]))
            for value, option_text in options:
                self._draw_option(key, value, option_text, mouse_pos)

        start_color = MUTED if self.start_rect.collidepoint(mouse_pos) else INK
        pygame.draw.rect(self.screen, start_color, self.start_rect, border_radius=CORNER_RADIUS)
        start = get_font(20 * SCALE, True).render("Start game", True, WHITE)
        self.screen.blit(start, start.get_rect(center=self.start_rect.center))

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
        needs_draw = True
        while True:
            for event in pygame.event.get():
                needs_draw = True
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

            if needs_draw:
                self.draw()
                needs_draw = False
            self.clock.tick(60)
