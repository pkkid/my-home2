"""Chest of drawers without handles: full-width fronts that lap over the sides, with a slanted finger gap over each."""
from cubes import *


def build():
    w, d, h = 0.80, 0.48, 1.00; f = 0.019; y0 = -d / 2; parts = [board("top", (-w / 2, y0, h - 0.030), (w / 2, d / 2, h), W, "x", 3, bevel=0.0012)]
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - 0.019))); parts.append(board("side", (a, y0 + f + 0.001, 0), (b, d / 2, h - 0.0302), W, "z", 5 + s, bevel=0.001))
    parts.append(board("inside", (-w / 2 + 0.019, y0 + f + 0.030, 0.0), (w / 2 - 0.019, y0 + f + 0.032, h - 0.0302), W, "x", 9, bevel=0)); parts.append(board("plinth", (-w / 2 + 0.019, y0 + 0.030, 0), (w / 2 - 0.019, y0 + 0.046, 0.05), W, "x", 10, bevel=0.001))
    lo, gap = 0.030, 0.016; n = 4; H = (h - 0.030 - lo - n * gap) / n
    for i in range(n):                                         # the upper edge of each front slants down to the back, so that fingers find a grip
        z0 = lo + i * (H + gap); z1 = z0 + H; e = 0.0012; sec = [(y0 + e, z0), (y0 + f, z0), (y0 + f, z1 - 0.012), (y0 + e * 1.4, z1), (y0 + 0.0002, z1 - e * 0.8), (y0, z1 - e * 2), (y0, z0 + e)]
        parts.append(loft("front", [[(x, y, z) for y, z in sec] for x in (-w / 2 + 0.0005, w / 2 - 0.0005)], W, seed=20 + i, angle=25)); parts.append(board("drawer", (-w / 2 + 0.030, y0 + f, z0 + 0.012), (w / 2 - 0.030, y0 + f + 0.012, z1 - 0.030), W, "x", 30 + i, bevel=0))
    fuse("chest", parts)
