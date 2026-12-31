"""A small marble corner shelf with a low back on both walls. The backs start at full height in the corner and sweep down to the front."""
from bathkit import *


def winged(s, high, seed=0, t=0.009):
    M = "marble-white-gray"; h = s / 2; q = [(-h, h), (-h, -h), (-h + 0.012, -h)] + [(-h + 0.012 + (s - 0.012) * math.sin(a) ** 0.9, h - 0.012 - (s - 0.012) * math.cos(a) ** 0.9) for a in (math.pi / 2 * i / 12 for i in range(1, 13))] + [(h, h)]
    e = lambda i: inset(q, i); base = stack("shelf", [(e(0.003), 0), (e(0.0008), 0.0010), (e(0), 0.003), (e(0), 0.011), (e(0.0010), 0.0132), (e(0.003), 0.014)], M, flat=True, angle=50, role="dynamic"); parts = [base]
    line = [(0, 0.0125), (s - 0.001, 0.0125), (s - 0.001, 0.0225)] + [(s * (1 - 0.72 * k) - 0.001, 0.0225 + (high - 0.0225) * math.sin(k * math.pi / 2) ** 0.85) for k in (i / 9 for i in range(1, 10))] + [(0, high)]            # along the wall, height
    for wall in (0, 1):
        rings = []
        for i, d in ((0.0, 0.0), (0.0, t - 0.0025), (0.0008, t - 0.0008), (0.0025, t)): rings.append([(-h + a, h - d - 0.0001 * wall, z) if wall == 0 else (-h + d + 0.0001, h - a, z) for a, z in inset([(max(a, t - 0.0006), z - 0.0004) for a, z in line] if wall else line, i)])
        o = loft("back", rings, M, first=True, last=True, role="dynamic", flat=True, angle=50); parts.append(o)
    for o in parts: world_uv(o)
    o = fuse("shelf", parts, "dynamic")
    for l in o.data.uv_layers[0].data: l.uv = (l.uv.x + seed * 0.37, l.uv.y + seed * 0.21)
