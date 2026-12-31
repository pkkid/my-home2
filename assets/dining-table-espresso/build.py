"""Dining table for six: a wide top whose underside is cut back to a thin edge, a low apron, and four square legs that taper and lean outward."""
from bl.common import *
from tablekit import *

W, D, H, TOP = 1.92, 1.02, 0.754, 0.030


def build():
    w, d = W / 2, D / 2; mat = "wood-walnut-espresso"; e = [(-w, -d), (w, -d), (w, d), (-w, d)]
    slab("top", rounded(e, 0.004, 2), H - TOP, H, mat, edge=0.0022, strips=[-0.352, -0.206, -0.031, 0.128, 0.297], seed=3, under=0.030)
    parts = []; z = H - TOP; ax, ay = w - 0.150, d - 0.135; low = z - 0.078
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = (sx * ax, sy * ay); f = (sx * (ax + 0.062), sy * (ay + 0.058)); k = 7
            path = [Vector((a[0] + (f[0] - a[0]) * t, a[1] + (f[1] - a[1]) * t, z * (1 - t))) for t in (i / k for i in range(k + 1))]
            parts.append(bar("leg", path, [0.088 - 0.036 * (i / k) ** 1.15 for i in range(k + 1)], [0.088 - 0.036 * (i / k) ** 1.15 for i in range(k + 1)], mat, across=(1, 0, 0), r=0.0045, ease=0.002, seed=11 + sx + 3 * sy))
    for s in (-1, 1):
        parts.append(board("apron", (-ax + 0.03, s * (ay + 0.024) - 0.011, low), (ax - 0.03, s * (ay + 0.024) + 0.011, z), mat, "x", 5 + s, 0.002)); parts.append(board("apron", (s * (ax + 0.024) - 0.011, -ay + 0.03, low), (s * (ax + 0.024) + 0.011, ay - 0.03, z), mat, "y", 9 + s, 0.002))
    ground(fuse("frame", parts))
