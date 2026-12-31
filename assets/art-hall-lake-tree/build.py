"""Small canvas, tree at a blue lake."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("canvas", "hall-lake-tree", (0.225, 0.31), depth=0.035)
