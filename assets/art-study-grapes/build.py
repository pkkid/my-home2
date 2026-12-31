"""Ink painting of grapes, black frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "study-grapes", (0.5, 0.54), width=0.04, mat="paint-black-wood", depth=0.022, glass=True)
