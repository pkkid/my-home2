"""Pendant over the sink, shorter."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from lights import pendant


def build(): pendant(0.50, 0.060, 0.155)
