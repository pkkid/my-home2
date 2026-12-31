"""Wide canvas, red tree."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("canvas", "hall-red-tree", (1.52, 0.51), depth=0.038)
