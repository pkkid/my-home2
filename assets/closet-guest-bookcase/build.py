"""Low oak bookcase, three open shelves."""
from lowerkit import *


W = "wood-oak-brown"


def build():
    X, F, K, H = 0.475, -0.14, 0.14, 1.12; p = [board("top", (-X, F, H - 0.022), (X, K, H), W, "x", 0.003, 1), board("rail", (-X + 0.02, F + 0.006, H - 0.10), (X - 0.02, F + 0.024, H - 0.022), W, "x", 0.002, 2), board("back", (-X + 0.02, K - 0.010, 0.06), (X - 0.02, K - 0.004, H - 0.02), W, "x", 0, 3)]
    p += [board("side", (s * (X - 0.012) - 0.010, F + 0.004, 0), (s * (X - 0.012) + 0.010, K - 0.002, H - 0.022), W, "z", 0.002, 4 + s) for s in (-1, 1)]
    for i, z in enumerate((0.22, 0.48, 0.74)): p += [board("shelf", (-X + 0.022, F + 0.010, z), (X - 0.022, K - 0.010, z + 0.020), W, "x", 0.0015, 7 + i), board("lip", (-X + 0.022, F + 0.006, z - 0.030), (X - 0.022, F + 0.024, z + 0.021), W, "x", 0.002, 11 + i)]
    fuse("bookcase", p)
