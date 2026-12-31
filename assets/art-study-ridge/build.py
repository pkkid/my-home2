"""Canvas, brown mountain ridges."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("canvas", "study-ridge", (0.6, 0.64), depth=0.035)
