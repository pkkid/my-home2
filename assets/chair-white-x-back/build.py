"""Kitchen chair painted cream white: posts that sweep back, a curved crest board on top of them, two crossed slats, two curved slats under those, and a dished brown wood seat."""
from bl.common import *
from tablekit import *


W = "paint-furniture-white"


def build():
    parts = []; line = smooth_line([(0.222, 0.0), (0.186, 0.22), (0.172, 0.43), (0.178, 0.62), (0.192, 0.78), (0.206, 0.905)], 12)      # (y, z) of the posts
    at = lambda h: next(a[0] + (b[0] - a[0]) * (h - a[1]) / (b[1] - a[1]) for a, b in zip(line, line[1:]) if a[1] - 1e-9 <= h <= b[1] + 1e-9); px = 0.188
    for s in (-1, 1): parts.append(ground(bar("post", [(s * (px + 0.004 * (1 - z / 0.9)), y, z) for y, z in line], [0.030] * len(line), [0.030 + 0.012 * math.sin(math.pi * min(1, z / 0.86)) for _, z in line], W, r=0.004, ease=0.0012, seed=s + 2)))
    bow = lambda x, hw, d: d * (1 - (x / hw) ** 2)
    n = 14; hw = 0.2235; pts = [(-hw + 2 * hw * i / n) for i in range(n + 1)]
    parts.append(bar("crest", [(x, 0.200 + bow(x, hw, 0.026), 0.9375) for x in pts], 0.085, 0.024, W, across=(0, 0, 1), r=0.007, corner=3, ease=0.003, seed=5))
    for z, k in ((0.668, 0), (0.603, 1)): parts.append(bar("slat", [(x * 0.80, at(z) + 0.001 + bow(x, hw, 0.022), z) for x in pts[::2] + ([] if n % 2 == 0 else [pts[-1]])], 0.034, 0.014, W, across=(0, 0, 1), r=0.004, ease=0, seed=8 + k))
    for s in (-1, 1):                                          # the crossed slats, halved where they meet
        P = []
        for i in range(9): t = i / 8; x = s * (-0.176 + 0.352 * t); z = 0.680 + 0.222 * t; P.append((x, at(min(z, 0.9)) + bow(x, hw, 0.022) + 0.0008 * s, z))
        parts.append(bar("cross", P, 0.030, 0.0135, W, across=(-s * 0.533, 0, 0.846), r=0.004, ease=0, seed=11 + s))
    y0, y1 = -0.196, 0.172; h0, h1 = 0.372, 0.4335
    for s in (-1, 1): parts.append(ground(bar("leg", [(s * 0.183, y0 - 0.006, 0), (s * 0.182, y0 - 0.002, 0.2), (s * 0.181, y0, h1)], [0.028, 0.033, 0.037], [0.028, 0.033, 0.037], W, r=0.004, ease=0.0012, seed=s + 20)))
    parts.append(board("apron", (-0.166, y0 - 0.010, h0), (0.166, y0 + 0.010, h1), W, "x", 1, bevel=0.0025)); parts.append(board("apron", (-0.176, y1 - 0.010, h0), (0.176, y1 + 0.010, h1 + 0.010), W, "x", 2, bevel=0.0025))
    for s in (-1, 1): parts.append(board("apron", (s * 0.182 - 0.010, y0 + 0.014, h0), (s * 0.182 + 0.010, y1 - 0.015, h1), W, "y", 3 + s, bevel=0.0025))
    fuse("frame", parts)
    out = rounded([(-0.205, -0.236), (0.205, -0.236), (0.222, -0.120), (0.188, 0.153), (-0.188, 0.153), (-0.222, -0.120)], [0.035, 0.035, 0.05, 0.022, 0.022, 0.05], 5)
    out = [(x, y - 0.004 * math.cos(x / 0.205 * math.pi / 2) if y < -0.2 else y) for x, y in out]; dense = []
    for a, b in zip(out, out[1:] + out[:1]): m = max(1, round((Vector(b) - Vector(a)).length / 0.03)); dense += [tuple(Vector(a).lerp(Vector(b), i / m)) for i in range(m)]
    o = cushion("seat", dense, 0.4335, 0.4600, "wood-chestnut-dark", edge=0.0075, crown=-0.0055, bulge=0.0, rings=8, wrinkle=0.0); smooth(o, 60)
    for v in o.data.vertices:                                  # a saddle: low toward the back, a soft ridge to the front
        if v.co.z > 0.4585: f = max(0.0, 1 - ((v.co.x / 0.20) ** 2)) * max(0.0, 1 - ((v.co.y - 0.02) / 0.22) ** 2); v.co.z += -0.0045 * f + 0.0030 * f * math.exp(-(v.co.x / 0.035) ** 2) * max(0.0, -v.co.y / 0.2)
