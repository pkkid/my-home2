"""Pendant over the island."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from lights import pendant


def build(): pendant(0.76, 0.0635, 0.205)
