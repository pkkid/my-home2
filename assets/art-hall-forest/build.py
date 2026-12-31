"""Forest in the mist, white frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "hall-forest", (0.76, 0.61), width=0.05, mat="paint-furniture-white", depth=0.022, board='paint-efeee9', opening=(0.46, 0.32), glass=True)
