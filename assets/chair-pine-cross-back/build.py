"""A honey pine chair: deeply curved crest rail, two bent bars that cross, planked seat."""
from famkit import *


def build():
    W = "wood-pine-honey"; parts = []; SEAT = 0.445
    for k, s in enumerate((-1, 1)):                             # each back leg and its post are one bent piece
        path = [(s * 0.176, 0.219, 0.0), (s * 0.177, 0.199, 0.16), (s * 0.178, 0.181, 0.32), (s * 0.179, 0.176, 0.42), (s * 0.180, 0.178, 0.50), (s * 0.181, 0.187, 0.64), (s * 0.182, 0.202, 0.78), (s * 0.183, 0.222, 0.925)]
        o = bar("post", smooth_line(path, 14), [0.026 + 0.006 * min(1, i / 5) for i in range(15)], [0.030 + 0.014 * math.sin(math.pi * min(1, i / 13)) for i in range(15)], W, across=(1, 0, 0), r=0.004); parts.append(pine(o, "z", 2 + k * 5, 0.2 + 0.3 * k))
        f = bar("front-leg", [(s * 0.182, -0.196, 0), (s * 0.184, -0.200, 0.24), (s * 0.184, -0.200, SEAT - 0.022)], [0.026, 0.034, 0.036], [0.026, 0.034, 0.036], W, across=(1, 0, 0), r=0.004); parts.append(pine(f, "z", 4 + k * 3, 0.55 + 0.2 * k))
        side = box("rail", (s * 0.182 - 0.009, -0.184, SEAT - 0.082), (s * 0.182 + 0.009, 0.160, SEAT - 0.020), W, bevel=0.002); parts.append(pine(side, "y", 6 + k, 0.1 + 0.4 * k))
    for k, (y, z0) in enumerate(((-0.204, SEAT - 0.082), (0.178, SEAT - 0.082))): parts.append(pine(box("rail", (-0.168, y - 0.009, z0), (0.168, y + 0.009, SEAT - (0.020 if y < 0 else 0.003)), W, bevel=0.002), "x", 8 - k, 0.33 * k))
    out = rounded([(-0.206, -0.232), (0.206, -0.232), (0.1875, 0.1695), (-0.1875, 0.1695)], [0.030, 0.030, 0.006, 0.006], 5); seat = slab("seat", [(y, -x) for x, y in out], SEAT - 0.022, SEAT, W, edge=0.0045, seed=9, steps=3); seat.data.transform(Matrix.Rotation(math.radians(90), 4, "Z")); parts.append(seat)
    # the crest rail stands in front of the posts, bows away from the sitter, and is thicker at the top
    X = [0.2150 * k for k in (-1, -0.993, -0.978, -0.955, -0.92, -0.87, -0.75, -0.58, -0.38, -0.18, 0, 0.18, 0.38, 0.58, 0.75, 0.87, 0.92, 0.955, 0.978, 0.993, 1)]; rings = []
    for i, x in enumerate(X):
        t = x / 0.215; y = 0.2130 - 0.056 * t * t; e = max(0.0, abs(t) - 0.86) / 0.14; h = 0.5 * (0.090 - 0.040 * (1 - math.sqrt(max(0.0, 1 - e * e)))); zc = 0.905 - 0.004 * e; k = 1 - 0.35 * e ** 2; tx, ty = 1.0, -0.112 * t / 0.215; l = math.hypot(tx, ty); nx, ny = -ty / l, tx / l
        sec = [(0.0095, -h + 0.004), (0.0105, -h * 0.4), (0.0125, h * 0.4), (0.0130, h - 0.009), (0.0085, h - 0.0015), (0, h), (-0.0085, h - 0.0015), (-0.0130, h - 0.009), (-0.0110, h * 0.4), (-0.0095, -h * 0.4), (-0.0085, -h + 0.004), (-0.0045, -h), (0.0050, -h)]
        rings.append([(x + nx * a * k, y + ny * a * k, zc + b + 0.022 * (a / 0.013) * 0 + (b * 0.0)) for a, b in sec])
    crest = loft("crest", rings, W, hard=False, angle=60); parts.append(pine(crest, "x", 3, 0.42))
    for s in (-1, 1):                                          # the two bent bars, halved into each other
        P = []
        for i in range(15): t = 2 * i / 14 - 1; b = 0.030 * (1 - t * t); z = 0.678 + s * t * 0.196; y = 0.176 + (z - 0.48) * 0.075 + b + s * 0.0012; P.append((t * (0.168 - 0.002 * s), y, z + 0.018 * s * math.sin(math.pi * t) * 0.8))
        parts.append(pine(bar("bar", P, 0.026, 0.013, W, across=[(0.0 - (P[min(i + 1, 14)][2] - P[max(i - 1, 0)][2]), 0, P[min(i + 1, 14)][0] - P[max(i - 1, 0)][0]) for i in range(15)], r=0.003, ease=0), "x", 5 + s, 0.6 + 0.1 * s))
    fuse("chair", parts)
