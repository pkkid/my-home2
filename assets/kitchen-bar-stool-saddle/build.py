"""Saddle stool in dark rubbed brown: a slab dished along its length, the square leg tops showing through it, four legs that lean outward, rungs at two heights."""
from bl.common import *
from tablekit import *
W, D, H, T, M = 0.45, 0.25, 0.61, 0.036, "wood-walnut-espresso"


def build():
    n, m = 24, 6; dish = 0.026; e = 0.007; top = lambda x: H - dish * (1 - min(1, abs(x) / (W / 2)) ** 2); R = []
    for i in range(n + 1):
        x = -W / 2 + W * i / n; k = 0.010 if i in (0, n) else 0; x = max(-W / 2 + 0.0, min(W / 2, x)); y = D / 2 - k; z = top(x) - k * 0.5; b = top(x) - T + k * 0.4
        R.append([(x, y - e, z), (x, y - e * 0.3, z - e * 0.3), (x, y, z - e), (x, y, b + 0.005), (x, y - 0.005, b), (x, -y + 0.005, b), (x, -y, b + 0.005), (x, -y, z - e), (x, -y + e * 0.3, z - e * 0.3), (x, -y + e, z)])
    parts = [loft("seat", R, M, seed=3, angle=40)]; zt = H - T - 0.010; ax, ay, fx, fy = 0.155, 0.078, 0.200, 0.128; at = lambda sx, sy, z: Vector((sx * (fx + (ax - fx) * z / zt), sy * (fy + (ay - fy) * z / zt), z))
    for sx in (-1, 1):
        for sy in (-1, 1): parts.append(bar("leg", [at(sx, sy, zt * t) for t in (0, 0.5, 1)], 0.034, 0.034, M, across=(1, 0, 0), r=0.003, ease=0.0016, seed=sx + 2 * sy + 5))
        z = top(ax); parts.append(box("tenon", (sx * ax - 0.013, -ay - 0.013, z - 0.006), (sx * ax + 0.013, -ay + 0.013, z + 0.0010), "wood-walnut-espresso", bevel=0.0008)); parts.append(box("tenon", (sx * ax - 0.013, ay - 0.013, z - 0.006), (sx * ax + 0.013, ay + 0.013, z + 0.0010), "wood-walnut-espresso", bevel=0.0008))
    for s in (-1, 1):
        for z, w, long in ((0.165, 0.030, True), (0.245, 0.030, False), (zt - 0.030, 0.050, True), (zt - 0.030, 0.050, False)): a, b = (at(-1, s, z), at(1, s, z)) if long else (at(s, -1, z), at(s, 1, z)); parts.append(bar("rung", [a, a.lerp(b, 0.5), b], w, 0.017, M, across=(0, 0, 1), r=0.0025, ease=0, seed=9 + s + long * 4))
    ground(fuse("stool", parts))
