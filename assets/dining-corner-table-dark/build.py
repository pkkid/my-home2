"""Small round table of very dark wood on a turned column with three curved feet."""
from shapes import *


def build():
    M = "wood-cherry-dark"; p = [slab("top", [(0.225 * math.cos(a), 0.225 * math.sin(a)) for a in (math.tau * k / 48 for k in range(48))], 0.636, 0.660, M, edge=0.007, seed=1, steps=3), turned("column", [(0, 0.12), (0.022, 0.12), (0.034, 0.135), (0.036, 0.20), (0.026, 0.215), (0.030, 0.23), (0.040, 0.29), (0.032, 0.36), (0.021, 0.45), (0.019, 0.55), (0.028, 0.57), (0.022, 0.585), (0.060, 0.628), (0.062, 0.637), (0, 0.637)], M, 36, around=True)]
    for k in range(3): a = math.tau * k / 3 + 0.5; c, s = math.cos(a), math.sin(a); p.append(bar("foot", [(r * c, r * s, z) for r, z in smooth_line([(0.020, 0.175), (0.080, 0.165), (0.135, 0.095), (0.175, 0.030), (0.205, 0.014)], 14)], [0.030 - 0.008 * i / 14 for i in range(15)], [0.050 - 0.022 * i / 14 for i in range(15)], M, across=(-s, c, 0), r=0.006, seed=k)); ground(p[-1])
    lo = min(v.co.z for o in p for v in o.data.vertices)
    for o in p[2:]:
        for v in o.data.vertices: v.co.z -= lo * max(0, 1 - v.co.z / 0.12)
    fuse("table", p)
