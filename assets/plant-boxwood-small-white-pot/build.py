"""Small artificial plant with little round leaves on thin upright sprigs, in a square white pot."""
from bl.common import *
from bathkit import *

from grass import *


def round_leaves(seed, n, reach, center):
    rnd = random.Random(seed); G = Greens(4); gold = math.radians(137.508); stems = []; shape = lambda u: 0.0 if u >= 1 else math.sin(math.pi * min(1, 0.10 + 0.86 * u)) ** 0.55
    for i in range(n):
        q = (i + 0.5) / n; a = i * gold; e = Vector((math.cos(a), math.sin(a), 0)); L = reach * rnd.uniform(0.62, 1.12) * (1 - 0.18 * q); p = Vector((0, 0, center)) + e * 0.022 * q ** 0.5; tilt = 0.62 * q ** 0.6 + rnd.uniform(-0.08, 0.08); d = (e * math.sin(tilt) + Vector((0, 0, math.cos(tilt)))).normalized(); m = int(L / 0.0085); stems.append([p + d * L * t + e * 0.006 * t * t for t in (0, 0.35, 0.7, 0.97)])
        for j in range(m):
            t = (j + 1.2) / (m + 0.4); at = p + d * L * t + e * 0.006 * t * t
            for s in (0, 1):
                b = j * 1.57 + i + s * math.pi; side = d.orthogonal().normalized(); side.rotate(Matrix.Rotation(b, 3, d)); way = (d * 0.55 + side * 0.85).normalized(); G.blade(at, way, (d - way * d.dot(way)).normalized(), 0.0105 * rnd.uniform(0.75, 1.15) * (1.1 - 0.35 * t), 0.0076 * rnd.uniform(0.85, 1.1) * (1.1 - 0.3 * t), rnd.randrange(4), droop=0.4, ny=3, fold=0.18, shape=shape)
    G.done("leaves", "leaf-faux-round", both=True); fuse("stems", [rod("stem", s, [0.0009, 0.0008, 0.0006, 0.0004], "stem-green", 4) for s in stems], "dynamic")


def build(): pot(); round_leaves(5, 30, 0.092, 0.056)
