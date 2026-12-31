"""Small white plastic laundry basket with rows of slots, a rolled rim, and a grip hole at both ends."""
from bl.common import *
from bathkit import *

W, D, H, M = 0.342, 0.300, 0.225, "plastic-liner-white"


def build():
    n = 9; at = lambda k: (W - 0.060 + 0.040 * k, D - 0.060 + 0.040 * k, 0.050); ring = lambda k, i=0.0: rrect(at(k)[0] - 2 * i, at(k)[1] - 2 * i, at(k)[2], n)
    Q = 160; line = lambda k, i=0.0: spline([(x, y, 0) for x, y in ring(k, i)], Q)
    zs = [0.0, 0.006, 0.020, 0.045, 0.078, 0.090, 0.123, 0.135, 0.168, 0.185, 0.215]; V, F = [], []; slots = {(3, 4), (5, 6), (7, 8)}
    for z in zs: V += [(x * (0.97 if z == 0 else 1), y * (0.97 if z == 0 else 1), z) for x, y, _ in line(z / H)]
    for i in range(len(zs) - 1):
        for j in range(Q):
            if (i, i + 1) in slots and j % 5 in (1, 2, 3): continue
            k = (j + 1) % Q; F.append((i * Q + j, i * Q + k, (i + 1) * Q + k, (i + 1) * Q + j))
    F.append(tuple(range(Q))[::-1]); me = bpy.data.meshes.new("wall"); me.from_pydata(V, [], F); o = add("wall", me, M, role="dynamic"); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = 0.0026; s.offset = -1; apply(o); outward(o); smooth(o, 50); world_uv(o)
    rim = loft("rim", [[(x, y, z) for x, y, _ in line(1.0, i)] for i, z in ((0.006, 0.208), (-0.003, 0.207), (-0.0095, 0.210), (-0.012, 0.216), (-0.0095, 0.2225), (-0.002, H), (0.004, 0.2225), (0.006, 0.216), (0.006, 0.208))], M, role="dynamic", angle=70); outward(rim)
    fuse("basket", [o, rim], "dynamic")
