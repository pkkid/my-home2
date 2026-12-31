"""Small chapel print, dark frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "hall-chapel", (0.34, 0.3), width=0.035, mat="wood-mahogany-satin", depth=0.02, board='paint-e6dfd0', opening=(0.18, 0.14), glass=True)
