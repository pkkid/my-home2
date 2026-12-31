"""Three panels of a wooden fence with boards cut at the corners, 7.4 m in all. The boards face the street."""
import pathlib, sys
from bl.common import *


def build():
    rnd = random = __import__("random").Random(4); W, H, wood = 7.4, 1.72, "timber-raw-post"; v, f, uv = [], [], []
    def solid(P, y0, y1):                                              # a flat shape standing up, P seen from the front, its grain upright
        k, n = len(v), len(P); s, t = rnd.random(), rnd.randrange(7) / 7; v.extend((x, y0, z) for x, z in P); v.extend((x, y1, z) for x, z in P); put = lambda q, w: (f.append(q), uv.extend(w)); g = lambda p, o=0.0: (p[1] / 2.048 + s, (p[0] - P[0][0] + o) / 1.024 + t); put(tuple(k + i for i in range(n)), [g(p) for p in P]); put(tuple(k + n + i for i in range(n))[::-1], [g(p) for p in P][::-1])
        for i in range(n): j = (i + 1) % n; put((k + i, k + n + i, k + n + j, k + j), [g(P[i]), g(P[i], y1 - y0), g(P[j], y1 - y0), g(P[j])])
    n = round(W / 0.148); p = W / n
    for i in range(n): a, b, z, c = -W / 2 + i * p + 0.004 + rnd.uniform(-0.002, 0.002), -W / 2 + (i + 1) * p - 0.004, H + rnd.uniform(-0.008, 0.008), 0.03; y = rnd.uniform(-0.002, 0.002); solid([(a, 0.04), (b, 0.04), (b, z - c), (b - c, z), (a + c, z), (a, z - c)], y - 0.028, y - 0.010)
    for z in (0.30, 0.90, 1.48): solid([(-W / 2, z), (W / 2, z), (W / 2, z + 0.085), (-W / 2, z + 0.085)], -0.010, 0.030)
    for i in range(4): x = -W / 2 + 0.05 + i * (W - 0.10) / 3; solid([(x - 0.048, -0.5), (x + 0.048, -0.5), (x + 0.048, H + 0.06), (x - 0.048, H + 0.06)], 0.030, 0.125)
    me = bpy.data.meshes.new("fence"); me.from_pydata(v, [], f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for q in uv for c in q]); add("fence", me, wood, role="dynamic")
