"""Old sewing table in red-brown mahogany: three small drawers in the middle, a round bin with a lid at each end, and slim turned legs."""
from shapes import *

M = "wood-russet-varnished"


def oval(hx, r, n=10): return [(hx + r * math.cos(a), r * math.sin(a)) for a in (math.radians(-90 + 180 * i / n) for i in range(n + 1))] + [(-hx - r * math.cos(a), -r * math.sin(a)) for a in (math.radians(-90 + 180 * i / n) for i in range(n + 1))]


def build():
    p = [slab("top", oval(0.170, 0.178), 0.712, 0.730, M, edge=0.005, seed=1)]
    ends = loft("bins", [[(x, y, z) for x, y in oval(0.168, r)] for r, z in ((0.140, 0.395), (0.150, 0.402), (0.158, 0.44), (0.160, 0.50), (0.160, 0.700), (0.166, 0.704), (0.166, 0.712))], M, seed=2); p.append(grain(ends, "x", 2)); p.append(board("case", (-0.180, -0.168, 0.392), (0.180, 0.168, 0.712), M, "x", 0.002, 3))
    for i, (a, b) in enumerate(((0.402, 0.506), (0.512, 0.612), (0.618, 0.704))):
        p.append(board("drawer", (-0.172, -0.1755, a), (0.172, -0.16, b), M, "x", 0.004, 5 + i))
        for s in (-1, 1): p.append(place(turned("knob", [(0, 0), (0.005, 0), (0.005, 0.007), (0.010, 0.012), (0.0115, 0.017), (0.008, 0.0215), (0, 0.0225)], M, 20), (s * 0.095, -0.1755, (a + b) / 2), (0, -1, 0)))
    leg = [(0, 0), (0.0085, 0), (0.0105, 0.008), (0.0095, 0.018), (0.0075, 0.024), (0.0110, 0.034), (0.0085, 0.046), (0.0120, 0.14), (0.0145, 0.24), (0.0155, 0.30), (0.0120, 0.312), (0.0185, 0.322), (0.0185, 0.330), (0.0130, 0.338), (0.0200, 0.350), (0.0200, 0.405), (0, 0.405)]
    p += [place(grain(turned("leg", leg, M, 24), "z", sx + 3 * sy), (sx * 0.165, sy * 0.145, 0)) for sx in (-1, 1) for sy in (-1, 1)]; fuse("table", p)
