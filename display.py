# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import os
from functools import lru_cache
from typing import Tuple

import pygame

from constants import SCALE, WINDOW_WIDTH, WINDOW_HEIGHT

FONT_NAMES = "avenir,helveticaneue,segoeui,ubuntu,dejavusans,arial"
BOLD_FONT_NAMES = "avenirnext,segoeui,ubuntu,dejavusans,arial"


class Display:

    def __init__(self):
        # The game has no sound, and opening the audio device takes most of the time of pygame.init
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.init()
        self.window = pygame.Window("Atoll Game", (WINDOW_WIDTH // SCALE, WINDOW_HEIGHT // SCALE),
                                    allow_high_dpi=True)
        self.canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))

    def present(self):
        surface = self.window.get_surface()
        if surface.get_size() == self.canvas.get_size():
            surface.blit(self.canvas, (0, 0))
        else:
            # Non-Retina display: scale the image down to its resolution
            surface.blit(pygame.transform.smoothscale(self.canvas, surface.get_size()), (0, 0))
        self.window.flip()


def to_canvas(pos: Tuple[int, int]) -> Tuple[int, int]:
    return pos[0] * SCALE, pos[1] * SCALE


@lru_cache(maxsize=None)
def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont(BOLD_FONT_NAMES if bold else FONT_NAMES, size, bold=bold)
