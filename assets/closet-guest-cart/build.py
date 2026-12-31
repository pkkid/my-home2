"""Narrow shelf, four dark boards on round black posts."""
from lowerkit import *


def build():
    p = []; X, Y = 0.155, 0.125
    for i, z in enumerate((0.10, 0.44, 0.78, 1.125)): p.append(board("shelf", (-0.18, -0.15, z), (0.18, 0.15, z + 0.018), "wood-espresso", "x", 0.006, i))
    for x in (-X, X):
        for y in (-Y, Y): p.append(place(lathe("post", [(0, 0), (0.013, 0), (0.014, 0.01), (0.0125, 0.02), (0.0125, 1.128), (0, 1.128)], "plastic-black-satin", segments=16, role="dynamic"), (x, y, 0)))
    fuse("cart", p)
