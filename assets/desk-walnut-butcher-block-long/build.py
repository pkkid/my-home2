"""Two walnut worktops that meet with a fine joint. They lie on drawer units, which are separate assets."""
from bl.common import *
from famkit import *


def top(name, x0, x1, depth, seed, z0=0.698, z1=0.738):
    return slab(name, rounded([(x0, -depth / 2), (x1, -depth / 2), (x1, depth / 2), (x0, depth / 2)], 0.0015, 2), z0, z1, "wood-butcher-walnut", edge=0.0022, seed=seed)


def rail(x0, x1): return box("rail", (x0, 0.318, 0.655), (x1, 0.340, 0.6975), "metal-black-powder", bevel=0.001)


def build():
    fuse("desk-top", [top("a", -1.635, 0.0446, 0.71, 3), top("b", 0.0454, 1.635, 0.71, 9), rail(-1.63, 1.63)])
