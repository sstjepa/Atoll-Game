# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import os
from functools import lru_cache
from typing import Tuple

import pygame

from atoll.constants import SCALE, WINDOW_WIDTH, WINDOW_HEIGHT

# Avenir is left out: its regular weight on macOS is too thin for small text
FONT_NAMES = "helveticaneue,segoeui,ubuntu,dejavusans,arial"
BOLD_FONT_NAMES = "avenirnext,segoeui,ubuntu,dejavusans,arial"


# Screen height taken by the menu bar, the title bar and the Dock or taskbar, in window points
RESERVED_HEIGHT = 120


class Display:

    def __init__(self):
        # The game has no sound, and opening the audio device takes most of the time of pygame.init
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.init()
        width, height = WINDOW_WIDTH // SCALE, WINDOW_HEIGHT // SCALE
        desktop_width, desktop_height = pygame.display.get_desktop_sizes()[0]
        fit = min(1, desktop_width / width, (desktop_height - RESERVED_HEIGHT) / height)
        self.window = pygame.Window("Atoll Game", (round(width * fit), round(height * fit)), allow_high_dpi=True)
        self.canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.hand_cursor = False

    def present(self):
        surface = self.window.get_surface()
        if surface.get_size() == self.canvas.get_size():
            surface.blit(self.canvas, (0, 0))
        else:
            # Non-Retina or small display: scale the image down to its resolution
            surface.blit(pygame.transform.smoothscale(self.canvas, surface.get_size()), (0, 0))
        self.window.flip()

    def to_canvas(self, pos: Tuple[int, int]) -> Tuple[int, int]:
        width, height = self.window.size
        return round(pos[0] * WINDOW_WIDTH / width), round(pos[1] * WINDOW_HEIGHT / height)

    def show_clickable(self, clickable: bool):
        """Turns the cursor into a hand over things that can be clicked."""
        if clickable != self.hand_cursor:
            self.hand_cursor = clickable
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if clickable else pygame.SYSTEM_CURSOR_ARROW)


@lru_cache(maxsize=None)
def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont(BOLD_FONT_NAMES if bold else FONT_NAMES, size, bold=bold)


def cap_top(font: pygame.font.Font, center_y: float) -> int:
    """Top of a text whose capital letters are centered on the given height.

    Centering the whole image looks off, because the empty space above and below the letters differs."""
    cap_height = font.metrics("H")[0][3]
    return round(center_y + cap_height / 2 - font.get_ascent())
