"""Queen bed of light acacia planks: a headboard of horizontal boards between two uprights, one-board side rails, a low footboard, block feet.
The mattress and bedding are their own asset. The headboard is at +Y."""
from kidkit import *

M = "wood-acacia-weathered"; W, F, B, TOP = 0.84, -1.075, 1.075, 1.43


def build():
    p = []; hb = B - 0.062                                  # front of the uprights
    for s in (-1, 1): p.append(plank("upright", (s * (W - 0.088), hb, 0), (s * W, B, TOP), M, "z", "-y", 3 + 5 * (s > 0), seed=2 + s, edge=0.003))
    n, z1, h = 8, TOP, 0.1405
    for i in range(n):                                      # planks with an open joint between them, each set back a little differently
        z = z1 - i * (h + 0.0035); y = hb + 0.007 + (0.0012, 0, 0.0018, 0.0006, 0.0014, 0.0002, 0.001, 0.0016)[i]
        p.append(plank("board", (-W + 0.0885, y, z - h), (W - 0.0885, y + 0.024, z), M, "x", "-y", (1, 9, 4, 12, 6, 2, 10, 7)[i], seed=10 + i, flip=i % 3 == 1, edge=0.0026, every=0.06))
    p.append(box("back", (-W + 0.07, B - 0.030, 0.29), (W - 0.07, B - 0.014, TOP - 0.004), "wood-brown-black", 0)); p[-1] = grain(p[-1], "x", 4)
    fuse("headboard", p); p = []
    for s in (-1, 1):
        a, b = s * (W - 0.012), s * (W - 0.046); p.append(plank("rail", (a, F + 0.0465, 0.170), (b, hb - 0.0005, 0.420), M, "y", "x" if s > 0 else "-x", 4 + 4 * (s > 0), seed=30 + s, edge=0.003, every=0.09)); p.append(board("cleat", (s * (W - 0.0465), F + 0.05, 0.200), (s * (W - 0.075), hb - 0.003, 0.235), "wood-maple", "y", 0, 3))
        p.append(plank("foot", (s * (W - 0.004), F + 0.047, 0), (s * (W - 0.080), F + 0.115, 0.1695), M, "z", "x" if s > 0 else "-x", 6 + s, seed=40 + s, edge=0.003))
    for a, b, r in ((-W, -0.0009, 1), (0.0009, W, 11)): p.append(plank("footboard", (a, F, 0.168), (b, F + 0.046, 0.422), M, "x", "-y", r, seed=50 + r, edge=0.0034, every=0.08))
    for s in (-1, 1): p.append(plank("foot", (s * W * 0.998, F + 0.002, 0), (s * (W - 0.090), F + 0.0465, 0.1675), M, "z", "-y", 8 + s, seed=60 + s, edge=0.003))
    for i in range(12): y = F + 0.12 + i * (hb - F - 0.20) / 11; p.append(board("slat", (-W + 0.05, y - 0.035, 0.2352), (W - 0.05, y + 0.035, 0.250), "wood-maple", "x", 0, 70 + i))
    p.append(board("beam", (-0.03, F + 0.047, 0.180), (0.03, hb, 0.2350), "wood-maple", "y", 0, 90)); p += [board("post", (-0.025, y - 0.025, 0), (0.025, y + 0.025, 0.1799), "wood-maple", "z", 0, 91) for y in (-0.45, 0.35)]
    fuse("frame", p)
