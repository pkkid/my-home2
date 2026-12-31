"""Canvas, blue winter path."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("canvas", "hall-winter-path", (0.68, 0.45), depth=0.035)
