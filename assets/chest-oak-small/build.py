"""Old birch chest: overhanging top, two drawers with diamond knobs, an open bay below."""
from bl.common import *
from famkit import *
WOOD = "wood-birch-amber"


def knob(x, y, z, seed):
    """A carved wooden knob: a rounded diamond with a shallow dish."""
    n = 32; R = lambda k: [(abs(math.cos(a)) ** 1.25 * math.copysign(1, math.cos(a)) * k, abs(math.sin(a)) ** 1.25 * math.copysign(1, math.sin(a)) * k * 0.92) for a in (2 * math.pi * i / n for i in range(n))]
    rings = [[(x + a, y - d, z + b) for a, b in R(k)] for k, d in ((0.0085, 0), (0.0085, 0.006), (0.0125, 0.0095), (0.0205, 0.0125), (0.0222, 0.0150), (0.0205, 0.0178), (0.0165, 0.0186), (0.0095, 0.0160), (0.0010, 0.0152))]
    return loft("knob", rings, WOOD, hard=False, angle=60, seed=seed, role="shell")


def build():
    w, d, h, t = 0.180, 0.138, 0.632, 0.018; p = []
    top = slab("top", rounded([(-0.190, -0.160), (0.190, -0.160), (0.190, 0.160), (-0.190, 0.160)], 0.004, 3), 0.632, 0.650, WOOD, edge=0.006, strips=[-0.045, 0.06], seed=4, steps=4); p.append(top)
    for s, k in ((-1, 2), (1, 3)): p.append(board("side", (s * w, -d, 0), (s * (w - t), 0.152, h), WOOD, along="z", seed=k, bevel=0.0022))
    for z, k in ((0.028, 5), (0.300, 6), (0.618, 8)): p.append(board("rail", (-w + t, -d + 0.003, z), (w - t, 0.144, z + 0.013), WOOD, seed=k, bevel=0.0012))
    p.append(board("kick", (-w + t, -d + 0.012, 0), (w - t, -d + 0.028, 0.028), WOOD, seed=11, bevel=0.0012)); p.append(board("back", (-w + t, 0.144, 0.02), (w - t, 0.150, h), WOOD, along="z", seed=9, bevel=0))
    for z0, z1, k in ((0.3155, 0.4650, 21), (0.4680, 0.6160, 27)):
        f = board("drawer", (-w + t + 0.0014, -d - 0.004, z0), (w - t - 0.0014, -d + 0.014, z1), WOOD, seed=k, bevel=0.0045); p += [f, knob(0, -d - 0.004, (z0 + z1) / 2 + 0.006, k + 1)]
    p.append(box("dark", (-w + t, -d + 0.03, 0.313), (w - t, -d + 0.034, 0.618), "backing-black", bevel=0)); fuse("chest", p)
