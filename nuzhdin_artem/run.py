import sys
import os

# Ensure local package import
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from game.engine.game import Game


def main() -> None:
    game = Game()
    game.run()


if __name__ == "__main__":
    main()




