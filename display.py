from typing import Tuple

import pygame

from constants import SCALE, WINDOW_WIDTH, WINDOW_HEIGHT


class Display:

    def __init__(self):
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
