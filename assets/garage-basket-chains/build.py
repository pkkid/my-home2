"""Practice basket for disc golf: a ring of chains over a wire basket on a pole."""
from lowerkit import *


def build():
    M, S = "metal-black-powder", "steel-galvanized"; p = [rod("pole", [(0, 0, 0.02), (0, 0, 1.40)], 0.017, S, segments=16)]; ring = lambda r, z, t=0.005: rod("ring", [(r * math.cos(2 * math.pi * i / 32), r * math.sin(2 * math.pi * i / 32), z) for i in range(32)], t, M, segments=7, closed=True)
    p += [ring(0.30, 1.36, 0.008), ring(0.30, 1.28), ring(0.305, 0.74, 0.007), ring(0.29, 0.62), ring(0.27, 0.54, 0.006), ring(0.12, 0.54), ring(0.26, 0.012, 0.008)]
    for i in range(18): a = 2 * math.pi * i / 18; c, s = math.cos(a), math.sin(a); p += [rod("w", [(0.305 * c, 0.305 * s, 0.74), (0.27 * c, 0.27 * s, 0.54), (0.017 * c, 0.017 * s, 0.54)], 0.0024, M, segments=5)] + ([rod("w", [(0.30 * c, 0.30 * s, 1.36), (0.30 * c, 0.30 * s, 1.28)], 0.003, M, segments=5)] if i % 2 else []) + ([rod("spoke", [(0.30 * c, 0.30 * s, 1.36), (0, 0, 1.385)], 0.004, M, segments=6), rod("foot", [(0.26 * c, 0.26 * s, 0.012), (0, 0, 0.03)], 0.006, M, segments=6)] if i % 3 == 0 else [])
    for i in range(12):
        a = 2 * math.pi * i / 12; c, s = math.cos(a), math.sin(a); n = 15; P = [Vector(((0.26 * (1 - t) ** 1.7 + 0.035) * c, (0.26 * (1 - t) ** 1.7 + 0.035) * s, 1.35 - 0.50 * t)) for t in (k / n for k in range(n + 1))]
        for k in range(n):
            a0, b0 = P[k], P[k + 1]; d = (b0 - a0).normalized(); u = d.cross(Vector((-s, c, 0)) if k % 2 else d.orthogonal()).normalized(); m = (a0 + b0) / 2; L = (b0 - a0).length * 0.62; p.append(rod("link", [m + d * L * math.cos(t) + u * 0.0085 * math.sin(t) for t in (2 * math.pi * j / 8 for j in range(8))], 0.0021, S, segments=4, closed=True))
    fuse("basket", p)
