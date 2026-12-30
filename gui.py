# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import pygame
import sys
from typing import Tuple

from constants import SCALE, PANEL_LEFT, PANEL_WIDTH, WHITE, INK, MUTED, BORDER, ACCENT
from enums import Player, GameMode
from game import AtollGame
from ai import AtollAI
from board_view import get_board_view, make_stone, blit_centered
from display import Display, to_canvas, get_font
from menu import SetupMenu

CARD_HEIGHT = 72 * SCALE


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
        # The picture changes only after an event or a computer move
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
            text,
            True,
            color,
            wraplength=PANEL_LEFT + PANEL_WIDTH - int(x)
        )
        self.screen.blit(image, (x, y))
        return y + image.get_height()

    def _draw_player(self, player: Player, y: int):
        card = pygame.Rect(PANEL_LEFT, y, PANEL_WIDTH, CARD_HEIGHT)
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
        name = get_font(22 * SCALE, True).render(player.name.capitalize(), True, INK)
        self.screen.blit(
            name,
            name.get_rect(midleft=(card.left + 74 * SCALE, card.centery))
        )

        if self.game.game_mode == GameMode.HUMAN_VS_COMPUTER:
            role = "You" if player == self.game.human_player else "Computer"
            label = get_font(17 * SCALE).render(role, True, MUTED)
            self.screen.blit(
                label,
                label.get_rect(midright=(card.right - 22 * SCALE, card.centery))
            )

    def _status_text(self) -> str:
        if self.game.game_over:
            return f"{self.game.winner.name.capitalize()} wins!"
        if self._is_ai_turn():
            return "Computer is thinking…"
        return f"{self.game.current_player.name.capitalize()} to move"

    def _draw_panel(self):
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

        pygame.draw.line(
            self.screen,
            BORDER,
            (PANEL_LEFT, 748 * SCALE),
            (PANEL_LEFT + PANEL_WIDTH, 748 * SCALE),
            SCALE
        )
        for key, action, y in (("C", "Change", 764), ("R", "Reset", 792),
                               ("Esc", "Exit", 820)):
            self._draw_text(key, 17, INK, PANEL_LEFT, y * SCALE, bold=True)
            self._draw_text(action, 17, MUTED, PANEL_LEFT + 48 * SCALE, y * SCALE)

    def draw_board(self):
        hovered = self.board_view.field_at(to_canvas(pygame.mouse.get_pos()))
        if (self.game.game_over or not self._is_human_turn() or not hovered or not
        self.game.is_valid_move(
            *hovered
        )):
            hovered = None

        self.board_view.draw(self.screen, self.game, hovered)
        self._draw_panel()
        self.display.present()

    def handle_click(self, pos: Tuple[int, int]) -> bool:
        if self.game.game_over:
            return False

        field = self.board_view.field_at(pos)
        if field is None:
            print("Clicked outside the board")
            return False

        q, r = field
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
        return self.game.make_move(q, r)

    def _is_human_turn(self) -> bool:
        if self.game.game_mode == GameMode.HUMAN_VS_HUMAN:
            return True
        return self.game.current_player == self.game.human_player

    def _handle_mouse_click(self, pos: Tuple[int, int]):
        if self._is_human_turn():
            self.handle_click(pos)

    def _change_mode(self) -> bool:
        game = SetupMenu(self.display).run()
        if game is None:
            return False

        self.game = game
        self.starting_player = game.current_player
        self.ai = AtollAI(self.game)
        self.board_view = get_board_view(self.game.n)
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
                self._handle_mouse_click(to_canvas(event.pos))
            elif event.type == pygame.KEYDOWN:
                if not self._handle_keyboard_input(event.key):
                    return False
        return True

    def _is_ai_turn(self) -> bool:
        return (self.game.game_mode == GameMode.HUMAN_VS_COMPUTER and
                not self.game.game_over and
                self.game.current_player != self.game.human_player)

    def _execute_ai_move(self):
        difficulty = self.game.ai_difficulty
        if ai_move := self.ai.get_best_move(
                depth=difficulty.depth, time_limit=difficulty.time_limit
        ):
            q, r = ai_move
            self.game.make_move(q, r)
            self.needs_draw = True

    def _update_ai_state(
            self, current_time: int, ai_move_pending: bool,
            ai_move_time: int, ai_move_delay: int
    ) -> Tuple[bool, int]:
        if not self._is_ai_turn():
            return ai_move_pending, ai_move_time

        if not ai_move_pending:
            return True, current_time + ai_move_delay
        elif current_time >= ai_move_time:
            self._execute_ai_move()
            return False, ai_move_time
        return ai_move_pending, ai_move_time

    def run(self):
        running = True
        ai_move_delay = 500
        ai_move_pending = False
        ai_move_time = 0

        while running:
            current_time = pygame.time.get_ticks()

            if not self._process_events():
                running = False
                continue

            ai_move_pending, ai_move_time = self._update_ai_state(
                current_time, ai_move_pending, ai_move_time, ai_move_delay
            )

            if self.needs_draw:
                self.draw_board()
                self.needs_draw = False
            self.clock.tick(60)

        pygame.quit()
        sys.exit()
