"""River boats, silver frame."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "foyer-kit"))
import foyerkit


def build(): foyerkit.art("framed", "study-boats", (0.43, 0.59), width=0.015, mat="metal-silver-satin", depth=0.016, glass=True)
