# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

from display import Display
from gui import AtollGUI
from menu import SetupMenu


def main():
    display = Display()
    game = SetupMenu(display).run()
    if game is None:
        return
    gui = AtollGUI(game, display)
    gui.run()


if __name__ == "__main__":
    main()
