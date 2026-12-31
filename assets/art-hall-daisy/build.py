"""Daisy, dark gray-brown frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "hall-daisy", (0.66, 0.54), width=0.055, mat="wood-weathered-umber", depth=0.022, board='paint-efeee9', opening=(0.35, 0.24), glass=True)
