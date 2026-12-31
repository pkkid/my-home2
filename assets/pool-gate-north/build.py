"""Leaf of the pool gate: like the fence, with a frame, a latch, and two hinges. It hangs between the posts of the fence."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *



def build(): gate(1.001)
