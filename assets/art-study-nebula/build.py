"""Night blue print, black frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "study-nebula", (0.26, 0.31), width=0.022, mat="paint-black-wood", depth=0.02, board='paint-45647c', opening=(0.125, 0.165), glass=True)
