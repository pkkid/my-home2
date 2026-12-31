"""Water lily, dark cherry frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "study-lily", (0.3, 0.25), width=0.022, mat="wood-cherry-dark", depth=0.02, board='paint-5a2a34', opening=(0.165, 0.115), glass=True)
