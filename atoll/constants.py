# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

# Drawing density: 2 pixels per window point, for a sharp image on Retina displays
SCALE = 2

# Image dimensions, board position and side panel, in pixels
WINDOW_WIDTH = 1200 * SCALE
WINDOW_HEIGHT = 860 * SCALE
BOARD_CENTER = (400 * SCALE, 425 * SCALE)
BOARD_RADIUS = 392 * SCALE
PANEL_LEFT = 800 * SCALE
PANEL_WIDTH = 350 * SCALE

# Interface colors. All grays share one hue, about 204°, and only the lightness changes.
WHITE = (255, 255, 255)
BACKGROUND_LIGHT = (240, 243, 245)
BACKGROUND_DARK = (205, 212, 217)
INK = (38, 43, 46)
MUTED = (80, 88, 93)
DISABLED = (124, 134, 141)
BORDER = (180, 188, 193)
HOVER = (226, 231, 234)
ACCENT = (205, 72, 58)
ACCENT_ON_BLACK = (228, 125, 113)

# Board colors
WOOD = (247, 217, 176)
WOOD_LINE = (119, 92, 60)
FRAME_DARK = (48, 53, 56)
FRAME_LIGHT = (163, 169, 173)
LINE_ON_DARK = (135, 143, 148)
LINE_ON_LIGHT = (54, 59, 62)
LABEL_ON_DARK = (176, 182, 186)
LABEL_ON_LIGHT = (23, 26, 28)

# Shadows take the color of the surface they fall on
SHADOW = (28, 34, 38)
WOOD_SHADOW = (66, 42, 14)
