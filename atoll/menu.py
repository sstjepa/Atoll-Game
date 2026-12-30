# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import pygame

from atoll.constants import (
    SCALE, PANEL_LEFT, PANEL_WIDTH, WHITE, INK, MUTED, DISABLED, BORDER, HOVER
)
from atoll.board_view import get_board_view, make_stone, blit_centered
from atoll.display import Display, get_font, cap_top
from atoll.enums import Player, GameMode, AIDifficulty
from atoll.game import AtollGame

OPTION_HEIGHT = 44 * SCALE
OPTION_GAP = 8 * SCALE
LABEL_HEIGHT = 28 * SCALE
FIELD_GAP = 22 * SCALE
CORNER_RADIUS = 10 * SCALE
# The buttons of the menu and the game are in the same place. Clicks right after the screen changes are ignored,
# so a double click on one screen does not also press a button on the next
DOUBLE_CLICK_MS = 500
FOCUS_RING_GAP = 3 * SCALE
FOCUS_RING_WIDTH = 2 * SCALE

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
START = "start"

COPYRIGHT = "© 2025–2026 sstjepa · MIT License"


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

        # Field that the keyboard controls, or START. None until Tab is pressed and after a click
        self.focused = None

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
        font = get_font(18 * SCALE)
        label = font.render(text, True, color)
        label_rect = label.get_rect(centerx=rect.centerx, top=cap_top(font, rect.centery))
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
        mouse_pos = self.display.to_canvas(pygame.mouse.get_pos())
        self.display.show_clickable(self.start_rect.collidepoint(mouse_pos) or self._option_at(mouse_pos) is not None)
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
        start_font = get_font(20 * SCALE, True)
        start = start_font.render("Start game", True, WHITE)
        self.screen.blit(start, start.get_rect(centerx=self.start_rect.centerx,
                                               top=cap_top(start_font, self.start_rect.centery)))

        copyright_text = get_font(14 * SCALE).render(COPYRIGHT, True, MUTED)
        self.screen.blit(copyright_text, (PANEL_LEFT, self.start_rect.bottom + 14 * SCALE))

        self._draw_focus_ring()
        self.display.present()

    def _draw_focus_ring(self):
        if self.focused is None:
            return
        if self.focused == START:
            rect = self.start_rect
        else:
            rect = self.option_rects[(self.focused, self.choices[self.focused])]
        distance = FOCUS_RING_GAP + FOCUS_RING_WIDTH
        pygame.draw.rect(self.screen, INK, rect.inflate(2 * distance, 2 * distance), FOCUS_RING_WIDTH,
                         border_radius=CORNER_RADIUS + distance)

    def _option_at(self, pos):
        """Key and value of the option at the position, or None."""
        for (key, value), rect in self.option_rects.items():
            if self._is_enabled(key) and rect.collidepoint(pos):
                return key, value
        return None

    def _move_focus(self, step: int):
        order = [key for key, *_ in FIELDS if self._is_enabled(key)] + [START]
        if self.focused is None:
            self.focused = order[0 if step > 0 else -1]
        else:
            self.focused = order[(order.index(self.focused) + step) % len(order)]

    def _change_focused_choice(self, step: int):
        for key, _, options, _ in FIELDS:
            if key == self.focused:
                values = [value for value, _ in options]
                self.choices[key] = values[(values.index(self.choices[key]) + step) % len(values)]

    def _create_game(self) -> AtollGame:
        game = AtollGame(self.choices["board_size"])
        game.game_mode = self.choices["game_mode"]
        game.current_player = self.choices["starting_player"]
        game.human_player = self.choices["human_player"]
        game.ai_difficulty = self.choices["ai_difficulty"]
        return game

    def run(self) -> AtollGame | None:
        needs_draw = True
        opened = pygame.time.get_ticks()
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
                    elif event.key == pygame.K_SPACE and self.focused == START:
                        return self._create_game()
                    elif event.key == pygame.K_TAB:
                        self._move_focus(-1 if event.mod & pygame.KMOD_SHIFT else 1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                        self._change_focused_choice(1)
                    elif event.key in (pygame.K_LEFT, pygame.K_UP):
                        self._change_focused_choice(-1)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if pygame.time.get_ticks() - opened < DOUBLE_CLICK_MS:
                        continue
                    self.focused = None
                    pos = self.display.to_canvas(event.pos)
                    if self.start_rect.collidepoint(pos):
                        return self._create_game()
                    if option := self._option_at(pos):
                        key, value = option
                        self.choices[key] = value

            if needs_draw:
                self.draw()
                needs_draw = False
            self.clock.tick(60)
