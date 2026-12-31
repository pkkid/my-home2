"""Queen bed on a black base, in front of a deep black headboard box with a hinged lid."""
from lowerkit import *


K, W = "paint-black-wood", 0.81


def build():
    """The bed runs from y=-1.2 (foot) to 0.86, the box from 0.88 to 1.2. The mattress is with the bedding."""
    p = []; F, B, H = 0.885, 1.200, 1.10
    p.append(board("front", (-W, F, 0.02), (W, F + 0.022, H - 0.032), K, "x", 0.006, 1)); p.append(board("back", (-W, B - 0.02, 0.02), (W, B, H - 0.032), K, "x", 0.002, 2))
    for s in (-1, 1): p.append(board("end", (s * W, F + 0.0225, 0.0), (s * (W - 0.022), B - 0.0205, H - 0.032), K, "z", 0.004, 3 + s))
    p.append(board("lid", (-W, F - 0.006, H - 0.030), (W, B - 0.085, H), K, "x", 0.007, 6)); p.append(board("strip", (-W, B - 0.083, H - 0.030), (W, B, H), K, "x", 0.005, 7)); fuse("headboard", p); q = []
    for x in (-0.70, 0.0, 0.70):                            # brass latches under the edge of the lid
        q.append(prism("plate", [(0, 0.017, 0.022, 0.004), (0.0016, 0.017, 0.022, 0.004)], "metal-brass-antique", wall=True, center=(x, H - 0.052))); q[-1].data.transform(Matrix.Translation((0, F, 0))); q.append(rod("pin", [(x - 0.012, F - 0.006, H - 0.046), (x + 0.012, F - 0.006, H - 0.046)], 0.0036, "metal-brass-antique")); q.append(box("tongue", (x - 0.006, F - 0.0070, H - 0.070), (x + 0.006, F - 0.0010, H - 0.036), "metal-brass-antique", 0.0015, role="dynamic"))
    fuse("latches", q); r = []
    for s in (-1, 1): r.append(board("rail", (s * 0.755, -1.180, 0.10), (s * 0.725, 0.880, 0.245), K, "y", 0.003, 10 + s))
    r += [board("foot", (-0.724, -1.180, 0.10), (0.724, -1.152, 0.245), K, "x", 0.003, 13), box("deck", (-0.724, -1.150, 0.205), (0.724, 0.880, 0.240), "fabric-ticking-black", 0.002)]
    r += [box("leg", (x - 0.03, y - 0.03, 0), (x + 0.03, y + 0.03, 0.1004), K, 0.004) for x in (-0.68, 0, 0.68) for y in (-1.10, -0.15, 0.80)]; fuse("base", r)
