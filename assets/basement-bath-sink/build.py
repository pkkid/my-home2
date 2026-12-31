"""Small sink: white ceramic top with a bowed front on a dark wood cabinet."""
from lowerkit import *
import bathkit as B


WOOD, CER = "wood-cherry-umber", "ceramic-white"


def dee(w, d, n=72, back=7.0, front=2.5, cy=0.0):
    """Straight behind, bowed in front."""
    out = []
    for i in range(n):
        a = -math.pi / 2 + 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); q = back if s > 0 else front; r = (abs(c) ** q + abs(s) ** q) ** (-1 / q); out.append((w / 2 * r * c, cy + d / 2 * r * s))
    return out


def build():
    top = 0.842; o = lambda i: B.inset(dee(0.64, 0.50), i); b = lambda k, cy: dee(0.47 * k, 0.305 * k, back=3.0, front=2.3, cy=cy)
    rings = [(o(0.115), 0.700), (o(0.070), 0.712), (o(0.030), 0.740), (o(0.008), 0.775), (o(0), 0.805), (o(0.001), 0.826), (o(0.006), 0.837), (o(0.014), top), (o(0.022), top)] + [(b(k, c), z) for k, c, z in ((1.02, -0.055, top - 0.0006), (0.985, -0.055, top - 0.005), (0.95, -0.055, top - 0.018), (0.86, -0.054, top - 0.060), (0.70, -0.052, top - 0.096), (0.45, -0.050, top - 0.113), (0.13, -0.048, top - 0.119))]
    s = B.stack("top", rings, CER, first=True, last=True, angle=60)
    B.turned("drain", [(0, 0.001), (0.013, 0.001), (0.021, 0.0025), (0.024, 0.0005), (0.024, -0.004)], "metal-bronze-dark", 28, at=(0, -0.048, top - 0.1185)); box("overflow", (-0.016, 0.082, top - 0.040), (0.016, 0.092, top - 0.031), "metal-bronze-dark", 0.003, role="dynamic")
    x, f, k, H = 0.235, -0.165, 0.245, 0.705; p = [board("side", (-x, f + 0.02, 0.06), (-x + 0.018, k, H), WOOD, "z", 0.002, 1), board("side", (x - 0.018, f + 0.02, 0.06), (x, k, H), WOOD, "z", 0.002, 2), board("rail", (-x, f, H - 0.055), (x, f + 0.02, H), WOOD, "x", 0.002, 3), box("in", (-x + 0.018, f + 0.02, 0.07), (x - 0.018, k, H - 0.06), "wood-brown-black", 0), board("base", (-x - 0.012, f - 0.012, 0.050), (x + 0.012, k, 0.085), WOOD, "x", 0.008, 4)]
    for sx in (-1, 1):
        for y in (f + 0.018, k - 0.03): p.append(board("foot", (sx * x - 0.030, y - 0.026, 0), (sx * x + 0.030, y + 0.026, 0.052), WOOD, "z", 0.012, 5))
        a, c = sorted((sx * 0.002, sx * (x - 0.004))); w, h = c - a, H - 0.155; at = ((a + c) / 2, f + 0.008, 0.092 + h / 2)
        d = B.panel("door", w, h, [(0, 0, 0.001), (0, 0.016, 0.001), (0.002, 0.018, 0.001), (0.042, 0.018, 0.001), (0.048, 0.010, 0.001), (0.056, 0.010, 0.001), (0.078, 0.016, 0.001)], WOOD, at); p.append(d)
        p.append(B.turned("knob", [(0.005, 0), (0.005, 0.010), (0.012, 0.016), (0.013, 0.021), (0.009, 0.026), (0, 0.027)], "metal-bronze-dark", 20, at=(sx * 0.030, f - 0.010, 0.50), toward=(0, -1, 0)))
    fuse("cabinet", p)
