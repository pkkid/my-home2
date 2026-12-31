"""City at a waterfall, brown frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "study-waterfall", (0.9, 0.53), width=0.022, mat="wood-oak-brown", depth=0.022, board='paint-efeee9', opening=(0.8, 0.43), glass=True)
