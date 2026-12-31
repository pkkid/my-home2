"""Walnut worktop with two black tapered legs at its right end. The left end lies on drawer units, which are separate assets."""
from bl.common import *
from famkit import *


def leg(x, y):
    """Straight black leg, round-edged and slightly tapered, with its mounting plate and an adjustable foot."""
    rings = [[(x + a * w / 0.05, y + b * w / 0.05, z) for a, b in rect(0.05, 0.05, 0.020, 4)] for w, z in ((0.0300, 0.012), (0.0325, 0.0135), (0.0340, 0.05), (0.0500, 0.690), (0.0500, 0.6925))]
    return [loft("leg", rings, "metal-black-powder"), box("plate", (x - 0.045, y - 0.045, 0.6925), (x + 0.045, y + 0.045, 0.6978), "metal-black-powder", bevel=0.0008), place(turned("foot", [(0, 0), (0.0145, 0), (0.0155, 0.002), (0.0155, 0.010), (0.009, 0.012), (0.009, 0.014)], "plastic-black-matte", segments=20), (x, y, 0))]


def build():
    t = slab("top", rounded([(-0.935, -0.3175), (0.935, -0.3175), (0.935, 0.3175), (-0.935, 0.3175)], 0.0015, 2), 0.698, 0.738, "wood-butcher-walnut", edge=0.0022, seed=5)
    fuse("desk", [t] + leg(0.872, -0.255) + leg(0.872, 0.255))
