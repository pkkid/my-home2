"""Queen bed in nearly black acacia: a panel headboard with uprights at the ends and in the middle, three wide boards, and a flat cap, thick side rails, block legs.
The mattress and bedding are their own asset. The headboard is at +Y."""
from kidkit import *

M = "wood-acacia-espresso"; W, F, B, TOP = 0.83, -1.10, 1.10, 1.286


def build():
    p = []; hb = B - 0.078; y0 = hb + 0.004                 # front of the uprights and of the rails between them
    for s in (-1, 1): p.append(plank("upright", (s * W, hb, 0), (s * (W - 0.092), B - 0.006, TOP - 0.0345), M, "z", "-y", 3 + 5 * (s > 0), seed=2 + s, edge=0.003))
    p.append(plank("cap", (-W, hb - 0.004, TOP - 0.034), (W, B, TOP), M, "x", "-y", 9, seed=5, edge=0.003, every=0.09)); inner = W - 0.0925
    p.append(plank("middle", (-0.046, y0, 0.34), (0.046, y0 + 0.03, TOP - 0.0345), M, "z", "-y", 1, seed=6, edge=0.0024))
    edges = [TOP - 0.0350, TOP - 0.0350 - 0.268, TOP - 0.0350 - 0.538, TOP - 0.0350 - 0.808]
    for s in (-1, 1):
        for i, (a, b) in enumerate(zip(edges, edges[1:])): p.append(plank("panel", (s * 0.0465, y0 + 0.0095 + 0.0008 * ((i + (s > 0)) % 2), b + 0.0016), (s * inner, y0 + 0.030, a), M, "x", "-y", (0, 5, 10)[i] + (s > 0), seed=10 + i * 3 + s, edge=0.0022, flip=s > 0, every=0.09))
    p.append(box("back", (-W + 0.05, B - 0.040, 0.30), (W - 0.05, B - 0.022, TOP - 0.036), "wood-brown-black", 0)); grain(p[-1], "x", 4); fuse("headboard", p); p = []
    for s in (-1, 1):
        p.append(plank("rail", (s * (W - 0.004), F + 0.092, 0.140), (s * (W - 0.044), hb - 0.0005, 0.390), M, "y", "x" if s > 0 else "-x", 4 + 4 * (s > 0), seed=30 + s, edge=0.003, every=0.1)); p.append(board("cleat", (s * (W - 0.0445), F + 0.05, 0.200), (s * (W - 0.075), hb - 0.003, 0.235), "wood-maple", "y", 0, 3))
        p.append(plank("leg", (s * W, F, 0), (s * (W - 0.092), F + 0.0915, 0.400), M, "z", "-y", 6 + s, seed=40 + s, edge=0.0034))
    p.append(plank("footboard", (-W + 0.0925, F + 0.006, 0.140), (W - 0.0925, F + 0.050, 0.390), M, "x", "-y", 2, seed=52, edge=0.003, every=0.09))
    for i in range(12): y = F + 0.14 + i * (hb - F - 0.22) / 11; p.append(board("slat", (-W + 0.05, y - 0.035, 0.2352), (W - 0.05, y + 0.035, 0.250), "wood-maple", "x", 0, 70 + i))
    p.append(board("beam", (-0.03, F + 0.051, 0.180), (0.03, hb, 0.2350), "wood-maple", "y", 0, 90)); p += [board("post", (-0.025, y - 0.025, 0), (0.025, y + 0.025, 0.1799), "wood-maple", "z", 0, 91) for y in (-0.45, 0.35)]
    fuse("frame", p)
