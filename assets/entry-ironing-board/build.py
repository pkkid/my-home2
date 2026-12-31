"""Folded ironing board leaning against the wall: pale blue padded cover, light steel legs folded flat along its back. The wall is at the rear."""
from shapes import *


def build():
    L = 1.32; half = smooth_line([(0, L), (0.055, L - 0.02), (0.105, L - 0.14), (0.150, L - 0.34), (0.168, L - 0.60), (0.170, 0.030)], 26); P = half + [(0.155, 0.010), (-0.155, 0.010)] + [(-x, z) for x, z in reversed(half[1:])]; top = extrude("cover", P, 0.026, "fabric-satin-dusty-blue", at=-0.036, bevel=0.008, segments=3); world_uv(top); M = "enamel-white-outdoor"; p = [top]
    p += [rod("leg", bend([(s * a, 0.004, z0), (s * b, 0.004, z1)], 2), 0.0095, M, 10) for s in (-1, 1) for a, z0, b, z1 in ((0.120, 0.075, 0.020, 1.02), )]; p += [rod("leg", [(-0.030, 0.016, 0.20), (-0.030, 0.016, 1.10)], 0.0095, M, 10), rod("leg", [(0.030, 0.016, 0.20), (0.030, 0.016, 1.10)], 0.0095, M, 10), rod("foot", [(-0.150, 0.004, 0.075), (0.150, 0.004, 0.075)], 0.0100, M, 10), rod("foot", [(-0.130, 0.016, 0.20), (0.130, 0.016, 0.20)], 0.0100, M, 10)]
    p += [place(turned("cap", [(0, 0), (0.0125, 0), (0.0125, 0.026), (0, 0.028)], "plastic-gray-shell", 12), (s * x, y, z), (s, 0, 0)) for s in (-1, 1) for x, y, z in ((0.138, 0.004, 0.075), (0.118, 0.016, 0.20))]
    for o in p: o["role"] = "shell"; o.data.transform(Matrix.Rotation(math.radians(-6.5), 4, "X"))
    lo = min(v.co.z for o in p for v in o.data.vertices); hi = max(v.co.y for o in p for v in o.data.vertices); mid = min(v.co.y for o in p for v in o.data.vertices)
    for o in p: o.data.transform(Matrix.Translation((0, -(hi + mid) / 2, -lo)))
    fuse("ironing-board", p)
