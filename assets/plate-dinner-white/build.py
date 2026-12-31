"""A white dinner plate, used: a little syrup and a few crumbs, which are gone once it is rinsed. Also a dinner on it, with a fork."""
from garagekit import *

from leftovers import crumbs, smear
from tableware import fork
from dinner import on_plate


W = 0.118 / 0.13      # 23.6 cm wide, so that it fits the wall cupboard
PROFILE = [(r * W, z) for r, z in [(0, 0.0045), (0.070, 0.0045), (0.074, 0.0), (0.079, 0.0), (0.081, 0.0045), (0.098, 0.0105), (0.118, 0.0168), (0.1285, 0.0190), (0.1300, 0.0205), (0.1285, 0.0220), (0.117, 0.0204), (0.097, 0.0145), (0.084, 0.0100), (0.076, 0.0085), (0, 0.0083)]]


def build():
    fuse("plate", [turned(PROFILE, (0, 0, 0), (0, 0, 1), "ceramic-white", 72, 60)], "dynamic"); fuse("leftovers", [smear(-0.018, 0.022, 0.0086, 0.030, "food-bun-crust", 4), smear(0.034, -0.012, 0.0086, 0.011, "food-bun-crust", 9), *crumbs(14, 0.064, 0.0084, "food-bun-crumb", 3)], "dynamic")
    on_plate(0.0084); f = fuse("fork", fork(), "dynamic"); f.data.transform(Matrix.Translation((-0.084, -0.068, 0.0135)) @ Matrix.Scale(0.86, 4))
