# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import math
import pygame
import sys
import threading
import time
from typing import Tuple

from atoll.constants import SCALE, PANEL_LEFT, PANEL_WIDTH, WHITE, INK, MUTED, BORDER, HOVER, ACCENT
from atoll.enums import Player, GameMode
from atoll.game import AtollGame
from atoll.ai import AtollAI, SearchCancelled
from atoll.board_view import STONE_MS, WIN_MS, get_board_view, make_stone, blit_centered
from atoll.display import Display, get_font, cap_top
from atoll.menu import CORNER_RADIUS, DOUBLE_CLICK_MS, OPTION_GAP, OPTION_HEIGHT, SetupMenu

CARD_HEIGHT = 72 * SCALE
# How far the card of the current player sticks out of the panel, so its text lines up with the rest
CARD_OVERHANG = 23 * SCALE

# Key, its name, action
BUTTONS = [(pygame.K_c, "C", "Change"), (pygame.K_r, "R", "Reset"), (pygame.K_ESCAPE, "Esc", "Exit")]

# Shortest time in seconds before the computer places its stone
AI_MOVE_DELAY = 0.5
AI_MOVE = pygame.event.custom_type()


class AtollGUI:

    def __init__(self, game: AtollGame, display: Display):
        self.display = display
        self.screen = display.canvas
        self.clock = pygame.time.Clock()

        self.game = game
        self.starting_player = game.current_player
        self.ai = AtollAI(game)
        self.board_view = get_board_view(game.n)
        self.panel_stones = {player: make_stone(player, 17 * SCALE) for player in
                             (Player.BLACK, Player.WHITE)}
        width = (PANEL_WIDTH - OPTION_GAP * (len(BUTTONS) - 1)) // len(BUTTONS)
        self.button_rects = {key: pygame.Rect(PANEL_LEFT + i * (PANEL_WIDTH + OPTION_GAP) // len(BUTTONS), 762 * SCALE,
                                              width, OPTION_HEIGHT)
                             for i, (key, _, _) in enumerate(BUTTONS)}
        self.opened = pygame.time.get_ticks()
        # The game in which the computer is choosing a move
        self.searched_game = None
        self.last_move_time = -math.inf
        # The picture changes only after an event and during an animation
        self.needs_draw = True

    def _draw_text(
            self,
            text: str,
            size: int,
            color,
            x: float,
            y: float,
            bold: bool = False
    ) -> int:
        """Draws text, wrapped to the panel width, and returns the y position below 
        it."""
        font = get_font(size * SCALE, bold)
        image = font.render(
            # The last two words stay together, so the last line is never a single word
            "\u00a0".join(text.rsplit(" ", 1)),
            True,
            color,
            wraplength=PANEL_LEFT + PANEL_WIDTH - int(x)
        )
        self.screen.blit(image, (x, y))
        return y + image.get_height()

    def _draw_player(self, player: Player, y: int):
        card = pygame.Rect(PANEL_LEFT, y, PANEL_WIDTH, CARD_HEIGHT).inflate(2 * CARD_OVERHANG, 0)
        # After a win the current player is still the winner
        if self.game.current_player == player:
            pygame.draw.rect(self.screen, WHITE, card, border_radius=12 * SCALE)
            pygame.draw.rect(
                self.screen, ACCENT if self.game.game_over else INK, card, 2 * SCALE,
                border_radius=12 * SCALE
            )

        blit_centered(
            self.screen,
            self.panel_stones[player],
            (card.left + 40 * SCALE, card.centery)
        )
        name_font = get_font(22 * SCALE, True)
        name = name_font.render(player.name.capitalize(), True, INK)
        name_top = cap_top(name_font, card.centery)
        self.screen.blit(name, (card.left + 74 * SCALE, name_top))

        if self.game.game_mode == GameMode.HUMAN_VS_COMPUTER:
            role = "You" if player == self.game.human_player else "Computer"
            role_font = get_font(17 * SCALE)
            label = role_font.render(role, True, MUTED)
            # On the same baseline as the name
            role_top = name_top + name_font.get_ascent() - role_font.get_ascent()
            self.screen.blit(label, label.get_rect(topright=(PANEL_LEFT + PANEL_WIDTH, role_top)))

    def _status_text(self) -> str:
        if self.game.game_over:
            return f"{self.game.winner.name.capitalize()} wins!"
        if self._is_ai_turn():
            return "Computer is thinking…"
        return f"{self.game.current_player.name.capitalize()} to move"

    def _draw_panel(self, mouse_pos: Tuple[int, int]):
        self._draw_text("Atoll", 54, INK, PANEL_LEFT, 44 * SCALE, bold=True)
        self._draw_text(f"Board side {self.game.n}", 17, MUTED, PANEL_LEFT, 116 * SCALE)

        self._draw_player(Player.BLACK, 172 * SCALE)
        self._draw_player(Player.WHITE, 252 * SCALE)

        y = self._draw_text(
            self._status_text(), 30, ACCENT if self.game.game_over else INK,
            PANEL_LEFT, 362 * SCALE, bold=True
        )
        if self.game.game_over:
            text = "The winning chain is marked on the board. Press R to play again."
        else:
            text = (
                f"Link your islands with an unbroken chain of stones. The linked "
                f"islands must span at least "
                f"{self.game.min_islands_to_win} of the {self.game.num_islands} "
                f"around the edge.")
        self._draw_text(text, 17, MUTED, PANEL_LEFT, y + 10 * SCALE)

        for key, key_name, action in BUTTONS:
            self._draw_button(self.button_rects[key], action, key_name, mouse_pos)

    def _draw_button(self, rect: pygame.Rect, action: str, key_name: str, mouse_pos: Tuple[int, int]):
        fill = HOVER if rect.collidepoint(mouse_pos) else WHITE
        pygame.draw.rect(self.screen, fill, rect, border_radius=CORNER_RADIUS)
        pygame.draw.rect(self.screen, BORDER, rect, SCALE, border_radius=CORNER_RADIUS)

        font = get_font(17 * SCALE)
        label = font.render(action, True, INK)
        hint = font.render(key_name, True, MUTED)
        gap = 7 * SCALE
        label_rect = label.get_rect(left=rect.centerx - (label.width + gap + hint.width) // 2,
                                    top=cap_top(font, rect.centery))
        self.screen.blit(label, label_rect)
        self.screen.blit(hint, (label_rect.right + gap, label_rect.top))

    def _button_at(self, pos: Tuple[int, int]) -> int | None:
        return next((key for key, rect in self.button_rects.items() if rect.collidepoint(pos)), None)

    def draw_board(self):
        mouse_pos = self.display.to_canvas(pygame.mouse.get_pos())
        elapsed = pygame.time.get_ticks() - self.last_move_time
        hovered = self.board_view.field_at(mouse_pos)
        if (self.game.game_over or not self._is_human_turn() or not hovered or not
        self.game.is_valid_move(
            *hovered
        )):
            hovered = None

        self.display.show_clickable(hovered is not None or self._button_at(mouse_pos) is not None)
        self.board_view.draw(self.screen, self.game, hovered, elapsed)
        self._draw_panel(mouse_pos)
        self.display.present()
        self.needs_draw = elapsed < (WIN_MS if self.game.game_over else STONE_MS)

    def _play(self, q: int, r: int) -> bool:
        played = self.game.make_move(q, r)
        if played:
            self.last_move_time = pygame.time.get_ticks()
        return played

    def handle_click(self, pos: Tuple[int, int]) -> bool:
        if self.game.game_over:
            return False

        field = self.board_view.field_at(pos)
        if field is None:
            if __debug__:
                print("Clicked outside the board")
            return False

        q, r = field
        if __debug__:
            valid = self.game.is_valid_move(q, r)
            if field in self.game.island_positions:
                name, status = "-", "island"
            else:
                name = self.board_view.field_label(q, r)
                status = "empty" if valid else f"occupied ({self.game.board[field].name})"

            print(
                f"Clicked position: (q={q}, r={r}) | Field: {name} | Status: {status} | "
                f"Valid move: {'YES' if valid else 'NO'}"
            )
        return self._play(q, r)

    def _is_human_turn(self) -> bool:
        if self.game.game_mode == GameMode.HUMAN_VS_HUMAN:
            return True
        return self.game.current_player == self.game.human_player

    def _handle_mouse_click(self, pos: Tuple[int, int]) -> bool:
        key = self._button_at(pos)
        if key is not None:
            if pygame.time.get_ticks() - self.opened < DOUBLE_CLICK_MS:
                return True
            return self._handle_keyboard_input(key)
        if self._is_human_turn():
            self.handle_click(pos)
        return True

    def _change_mode(self) -> bool:
        self.ai.cancelled = True
        game = SetupMenu(self.display).run()
        if game is None:
            return False

        self.game = game
        self.starting_player = game.current_player
        self.ai = AtollAI(self.game)
        self.board_view = get_board_view(self.game.n)
        self.opened = pygame.time.get_ticks()
        return True

    def _reset_game(self) -> bool:
        n_save = self.game.n
        mode_save = self.game.game_mode
        human_save = self.game.human_player
        difficulty_save = self.game.ai_difficulty

        self.game = AtollGame(n_save)
        self.game.game_mode = mode_save
        self.game.human_player = human_save
        self.game.ai_difficulty = difficulty_save
        self.game.current_player = self.starting_player

        self.ai.cancelled = True
        self.ai = AtollAI(self.game)
        return True

    def _handle_keyboard_input(self, key: int) -> bool:
        if key == pygame.K_ESCAPE:
            return False
        elif key == pygame.K_r:
            self._reset_game()
        elif key == pygame.K_c:
            return self._change_mode()
        return True

    def _process_events(self) -> bool:
        for event in pygame.event.get():
            self.needs_draw = True
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not self._handle_mouse_click(self.display.to_canvas(event.pos)):
                    return False
            elif event.type == AI_MOVE and event.game is self.game and event.move:
                self.searched_game = None
                self._play(*event.move)
            elif event.type == pygame.KEYDOWN:
                if not self._handle_keyboard_input(event.key):
                    return False
        return True

    def _is_ai_turn(self) -> bool:
        return (self.game.game_mode == GameMode.HUMAN_VS_COMPUTER and
                not self.game.game_over and
                self.game.current_player != self.game.human_player)

    def _search_ai_move(self, game: AtollGame, ai: AtollAI):
        """Runs in its own thread, so the window responds while the computer thinks."""
        start = time.monotonic()
        try:
            move = ai.get_best_move(depth=game.ai_difficulty.depth, time_limit=game.ai_difficulty.time_limit)
        except SearchCancelled:
            return
        time.sleep(max(0, AI_MOVE_DELAY - (time.monotonic() - start)))
        if not ai.cancelled:
            pygame.event.post(pygame.event.Event(AI_MOVE, game=game, move=move))

    def run(self):
        while self._process_events():
            if self._is_ai_turn() and self.searched_game is not self.game:
                self.searched_game = self.game
                threading.Thread(target=self._search_ai_move, args=(self.game, self.ai), daemon=True).start()

            if self.needs_draw:
                self.draw_board()
            self.clock.tick(60)

        self.ai.cancelled = True

        pygame.quit()
        sys.exit()
