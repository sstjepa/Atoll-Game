# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

from enum import Enum


class Player(Enum):
    BLACK = "X"
    WHITE = "O"
    EMPTY = " "

    def __str__(self) -> str:
        if self == Player.BLACK:
            return "BLACK (X)"
        return "WHITE (O)" if self == Player.WHITE else "EMPTY"


class GameMode(Enum):
    HUMAN_VS_HUMAN = 1
    HUMAN_VS_COMPUTER = 2


class AIDifficulty(Enum):
    EASY = (2, 1.0, "Easy")
    MEDIUM = (3, 2.0, "Medium")
    HARD = (4, 3.0, "Hard")
    VERY_HARD = (5, 5.0, "Very hard")

    def __init__(self, depth: int, time_limit: float, display_name: str):
        self.depth = depth
        self.time_limit = time_limit
        self.display_name = display_name
