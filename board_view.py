# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import math
import random
from functools import lru_cache
from typing import Tuple, Optional

import pygame

from constants import (
    WINDOW_WIDTH, WINDOW_HEIGHT, BOARD_CENTER, BOARD_RADIUS, BACKGROUND_LIGHT, BACKGROUND_DARK,
    WOOD, WOOD_LINE, FRAME_DARK, FRAME_LIGHT, FRAME_LINE, LABEL_ON_DARK, LABEL_ON_LIGHT, ACCENT
)
from display import get_font
from enums import Player
from game import AtollGame

SUPERSAMPLING = 2
FRAME_EXTENT = 1.4  # Frame width past the island ring, in grid steps
STONE_RADIUS = 0.42
LABEL_DISTANCE = 0.8
# How far the frame boundary is moved from a corner, so the corner label stays on the dark part
CORNER_SHIFT = 0.09
# The same for the boundary in the middle of each side, in grid steps clockwise
MIDDLE_SHIFTS = [-0.25, -0.25, 0.25, -0.25, -0.25, 0.25]

# Corners of the board clockwise from the top, as axial directions
CORNERS = [(0, -1), (1, -1), (1, 0), (0, 1), (-1, 1), (-1, 0)]

STONE_COLORS = {
    Player.BLACK: ((22, 25, 27), (44, 49, 52), (72, 78, 82)),
    Player.WHITE: ((186, 168, 145), (243, 233, 218), (255, 250, 241)),
}


def _lerp(a, b, t: float):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _gradient(size: Tuple[int, int], top_left, bottom_right) -> pygame.Surface:
    small = pygame.Surface((2, 2))
    middle = _lerp(top_left, bottom_right, 0.5)
    small.set_at((0, 0), top_left)
    small.set_at((1, 0), middle)
    small.set_at((0, 1), middle)
    small.set_at((1, 1), bottom_right)
    return pygame.transform.smoothscale(small, size)


def _wood_texture(size: Tuple[int, int]) -> pygame.Surface:
    rng = random.Random(7)
    texture = pygame.Surface(size)
    texture.fill(WOOD)
    # Vertical grain: random columns stretched along the height, from wide bands to fine fibers
    for columns, rows, strength in ((14, 2, 12), (90, 3, 10), (420, 5, 14)):
        grain = pygame.Surface((columns, rows))
        for x in range(columns):
            for y in range(rows):
                shade = rng.uniform(0, strength)
                grain.set_at((x, y), (255 - shade, 255 - shade * 1.3, 255 - shade * 1.7))
        texture.blit(pygame.transform.smoothscale(grain, size), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    texture.blit(_gradient(size, (255, 255, 255), (226, 220, 212)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    return texture


def _rounded_polygon(points, radius: float):
    outline = []
    for i, corner in enumerate(points):
        start = _lerp(corner, points[i - 1], radius / math.dist(corner, points[i - 1]))
        following = points[(i + 1) % len(points)]
        end = _lerp(corner, following, radius / math.dist(corner, following))
        for step in range(9):
            t = step / 8
            outline.append(_lerp(_lerp(start, corner, t), _lerp(corner, end, t), t))
    return outline


def make_stone(player: Player, radius: float) -> pygame.Surface:
    """Stone with its shadow, centered in the returned image."""
    big = radius * 4
    size = int(big * 3)
    center = size / 2
    edge, face, highlight = STONE_COLORS[player]

    # The shadow is blurred in its final size, because the blur at the larger size is very slow
    shadow = pygame.Surface((size // 4, size // 4), pygame.SRCALPHA)
    pygame.draw.circle(shadow, (0, 0, 0, 120), ((center + big * 0.09) / 4, (center + big * 0.13) / 4), radius)
    shadow = pygame.transform.gaussian_blur(shadow, max(1, round(radius * 0.09)))
    image = pygame.transform.smoothscale(shadow, (size, size))

    pygame.draw.circle(image, edge, (center, center), big)
    # Lit from the top left: circles that shrink towards the light
    for i in range(24):
        t = i / 23
        offset = -big * (0.03 + 0.16 * t)
        pygame.draw.circle(image, _lerp(face, highlight, t * 0.55), (center + offset, center + offset),
                           big * (0.94 - 0.5 * t))
    return pygame.transform.smoothscale(image, (size // 4, size // 4))


def blit_centered(target: pygame.Surface, image: pygame.Surface, center):
    target.blit(image, image.get_rect(center=(round(center[0]), round(center[1]))))


class BoardView:

    def __init__(self, game: AtollGame):
        self.n = game.n
        self.step = BOARD_RADIUS / (self.n + FRAME_EXTENT)
        self.positions = {pos: self._to_pixel(*pos) for pos in game.valid_positions}
        self.stones = {player: make_stone(player, self.step * STONE_RADIUS) for player in STONE_COLORS}
        self.ghosts = {player: stone.copy() for player, stone in self.stones.items()}
        for ghost in self.ghosts.values():
            ghost.set_alpha(120)
        self.background = self._render_background(game)

    def _to_pixel(self, q: float, r: float) -> Tuple[float, float]:
        return (BOARD_CENTER[0] + self.step * math.sqrt(3) / 2 * q,
                BOARD_CENTER[1] + self.step * (r + q / 2))

    def _corners(self, distance: float):
        return [self._to_pixel(q * distance, r * distance) for q, r in CORNERS]

    def _render_background(self, game: AtollGame) -> pygame.Surface:
        image = _gradient((WINDOW_WIDTH, WINDOW_HEIGHT), BACKGROUND_LIGHT, BACKGROUND_DARK)
        outline = _rounded_polygon(self._corners(self.n + FRAME_EXTENT), BOARD_RADIUS * 0.025)

        for offset, blur, alpha in ((0.045, 5, 70), (0.015, 2, 110)):
            shadow = pygame.Surface((WINDOW_WIDTH // 8, WINDOW_HEIGHT // 8), pygame.SRCALPHA)
            shift = BOARD_RADIUS * offset
            pygame.draw.polygon(shadow, (30, 38, 44, alpha), [((x + shift) / 8, (y + shift) / 8) for x, y in outline])
            shadow = pygame.transform.gaussian_blur(shadow, blur)
            image.blit(pygame.transform.smoothscale(shadow, image.get_size()), (0, 0))

        # The board is drawn larger and scaled down, which smooths all of its edges
        left = BOARD_CENTER[0] - BOARD_RADIUS
        top = BOARD_CENTER[1] - BOARD_RADIUS
        size = (BOARD_RADIUS * 2 * SUPERSAMPLING,) * 2

        def local(points):
            return [((x - left) * SUPERSAMPLING, (y - top) * SUPERSAMPLING) for x, y in points]

        board = pygame.Surface(size, pygame.SRCALPHA)
        self._draw_frame(board, local)
        self._draw_wood(board, local)
        self._draw_grid(board, local, game)

        mask = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), local(outline))
        board.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        image.blit(pygame.transform.smoothscale(board, (BOARD_RADIUS * 2,) * 2), (left, top))

        self._draw_labels(image, game)
        for pos in game.island_positions:
            blit_centered(image, self.stones[game.board[pos]], self.positions[pos])
        return image

    def _draw_frame(self, board: pygame.Surface, local):
        inner = self._corners(self.n - 1)
        outer = self._corners(self.n + FRAME_EXTENT)
        for i in range(6):
            j = (i + 1) % 6
            inner_middle = _lerp(inner[i], inner[j], 0.5)
            outer_middle = _lerp(outer[i], outer[j], 0.5 + MIDDLE_SHIFTS[i] / (self.n + FRAME_EXTENT))
            start = _lerp(outer[i], outer[j], CORNER_SHIFT)
            end = _lerp(outer[j], outer[(j + 1) % 6], CORNER_SHIFT)
            pygame.draw.polygon(board, FRAME_LIGHT, local([inner[i], start, outer_middle, inner_middle]))
            pygame.draw.polygon(board, FRAME_DARK, local([inner_middle, outer_middle, outer[j], end, inner[j]]))
        board.blit(_gradient(board.get_size(), (255, 255, 255), (205, 208, 211)), (0, 0),
                   special_flags=pygame.BLEND_RGB_MULT)

    def _draw_wood(self, board: pygame.Surface, local):
        points = local(self._corners(self.n - 1))
        wood = pygame.Surface(board.get_size(), pygame.SRCALPHA)
        wood.blit(_wood_texture(board.get_size()), (0, 0))
        mask = pygame.Surface(board.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), points)
        wood.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        board.blit(wood, (0, 0))

    def _draw_grid(self, board: pygame.Surface, local, game: AtollGame):
        width = max(3, round(self.step * 0.028 * SUPERSAMPLING))
        for pos, start in self.positions.items():
            for dq, dr in ((1, 0), (0, 1), (-1, 1)):
                neighbor = (pos[0] + dq, pos[1] + dr)
                if neighbor not in self.positions:
                    continue
                islands = (pos in game.island_positions) + (neighbor in game.island_positions)
                if islands < 2:
                    color = FRAME_LINE if islands else WOOD_LINE
                    pygame.draw.line(board, color, *local([start, self.positions[neighbor]]), width)

    def _draw_labels(self, image: pygame.Surface, game: AtollGame):
        n = self.n
        font = get_font(max(20, min(34, round(self.step * 0.3))))

        def draw(text: str, ring_pos, direction):
            on_light = game.board.get(ring_pos) == Player.WHITE
            label = font.render(text, True, LABEL_ON_LIGHT if on_light else LABEL_ON_DARK)
            blit_centered(image, label, self._to_pixel(ring_pos[0] + direction[0] * LABEL_DISTANCE,
                                                       ring_pos[1] + direction[1] * LABEL_DISTANCE))

        for i in range(2 * n - 1):
            line = i - (n - 1)
            letter = chr(ord("A") + i)
            draw(letter, (line, max(-n, -line - n)), (0, -1))
            draw(letter, (line, min(n, n - line)), (0, 1))
            if line <= 0:
                draw(str(i + 1), (-n, line + n), (-1, 1))
            if line >= 0:
                draw(str(i + 1), (n, line - n), (1, -1))

    def field_at(self, point: Tuple[float, float]) -> Optional[Tuple[int, int]]:
        pos = min(self.positions, key=lambda p: math.dist(self.positions[p], point))
        return pos if math.dist(self.positions[pos], point) < self.step / 2 else None

    def field_label(self, q: int, r: int) -> str:
        return f"{chr(ord('A') + q + self.n - 1)}{q + r + self.n}"

    def draw(self, target: pygame.Surface, game: AtollGame, hovered: Optional[Tuple[int, int]] = None):
        target.blit(self.background, (0, 0))

        for pos, player in game.board.items():
            if player != Player.EMPTY and pos not in game.island_positions:
                blit_centered(target, self.stones[player], self.positions[pos])

        if hovered:
            blit_centered(target, self.ghosts[game.current_player], self.positions[hovered])

        if game.game_over:
            # The winning move is always part of the winning chain
            chain = next(c for c in game.get_connected_components(game.winner) if game.last_move in c)
            for pos in chain:
                pygame.draw.aacircle(target, ACCENT, self.positions[pos], self.step * STONE_RADIUS,
                                     max(4, round(self.step * 0.07)))
        elif game.last_move:
            pygame.draw.aacircle(target, ACCENT, self.positions[game.last_move], self.step * 0.1)


@lru_cache(maxsize=None)
def get_board_view(size: int) -> BoardView:
    """One view for each board size, shared by the menu preview and the game."""
    return BoardView(AtollGame(size))
