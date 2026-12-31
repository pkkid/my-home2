"""Canvas, birches in autumn."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("canvas", "hall-birch", (0.51, 0.76), depth=0.035)
