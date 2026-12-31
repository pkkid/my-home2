"""Thin black board with softly rounded front edges, on hidden brackets."""
from bl.common import *
from famkit import *


def build():
    o = slab("shelf", rounded([(-0.125, -0.125), (0.125, -0.125), (0.125, 0.125), (-0.125, 0.125)], [0.002, 0.004, 0.0005, 0.0005], 2), 0, 0.030, "paint-ledge-black", edge=0.0018, seed=3)
