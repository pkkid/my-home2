"""Oval dining table: a dark brown top with one leaf in the middle, a cream apron that follows the oval, and four stout turned legs with square blocks."""
from bl.common import *
from tablekit import *
L, D, H, TOPW, CREAM = 1.75, 1.07, 0.765, "wood-cherry-umber", "paint-furniture-cream"


def oval(a, b, n=72, p=2.35): return [(math.copysign(abs(math.cos(t)) ** (2 / p), math.cos(t)) * a, math.copysign(abs(math.sin(t)) ** (2 / p), math.sin(t)) * b) for t in (2 * math.pi * i / n for i in range(n))]


def build():
    O = oval(L / 2, D / 2); parts = []
    for k, (lo, hi) in enumerate(((-9, -0.2005), (-0.1995, 0.1995), (0.2005, 9))):      # two halves and the leaf between them
        n = len(O); q = []
        for i in range(n):
            a, b = O[i], O[(i + 1) % n]
            if lo <= a[0] <= hi: q.append(a)
            for c in ((lo, hi) if b[0] > a[0] else (hi, lo)):
                if (a[0] - c) * (b[0] - c) < 0: t = (c - a[0]) / (b[0] - a[0]); q.append((c, a[1] + (b[1] - a[1]) * t))
        parts.append(slab("top", q, H - 0.028, H, TOPW, edge=0.005, seed=3 + k, steps=3))
    fuse("top", parts); body = []; ring = []
    for a, b in zip(oval(L / 2 - 0.085, D / 2 - 0.085), oval(L / 2 - 0.107, D / 2 - 0.107)): ring.append([(a[0], a[1], H - 0.128), (a[0], a[1], H - 0.0275), (b[0], b[1], H - 0.0275), (b[0], b[1], H - 0.128)])
    body.append(loft("apron", ring, CREAM, closed=True, caps=False, angle=35)); bead = []
    for a in oval(L / 2 - 0.081, D / 2 - 0.081): k = 0.984; bead.append([(a[0], a[1], H - 0.129), (a[0], a[1], H - 0.119), (a[0] * k, a[1] * k, H - 0.117), (a[0] * k, a[1] * k, H - 0.131)])
    body.append(loft("bead", bead, CREAM, closed=True, caps=False, angle=60))
    P = [(0, 0), (0.017, 0), (0.021, 0.006), (0.024, 0.024), (0.022, 0.044), (0.016, 0.052), (0.019, 0.060), (0.022, 0.066), (0.019, 0.074), (0.021, 0.100), (0.027, 0.200), (0.035, 0.330), (0.040, 0.410), (0.039, 0.450), (0.031, 0.478), (0.026, 0.486), (0.036, 0.496), (0.038, 0.506), (0.034, 0.516), (0.026, 0.522), (0.026, 0.530), (0.037, 0.538), (0.040, 0.548), (0.040, 0.560), (0.030, 0.568), (0, 0.568)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.615, sy * 0.352; body.append(place(turned("leg", P, CREAM, segments=32), (x, y, 0))); body.append(box("block", (x - 0.041, y - 0.041, 0.560), (x + 0.041, y + 0.041, H - 0.029), CREAM, bevel=0.004))
            for dx, dz in ((-0.018, -0.03), (0.018, -0.03), (-0.018, 0.03), (0.018, 0.03)): body.append(place(lathe("bolt", [(0.0055, 0), (0.0055, 0.002), (0.003, 0.0042), (0, 0.0046)], CREAM, segments=10), (x + dx, y + sy * 0.041, 0.665 + dz), (0, sy, 0)))
    fuse("base", body)
