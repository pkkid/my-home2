"""Tall branches of pink cloth blossom, thick with flowers below and thin at the ends, in a dark blue vase."""
from bl.common import *
from silk import *


def build():
    h = 0.170; turned("vase", [(0, 0.0004), (0.029, 0.0004), (0.0315, 0.0025), (0.0385, 0.022), (0.0430, 0.050), (0.0415, 0.080), (0.0330, 0.112), (0.0240, 0.136), (0.0215, 0.150), (0.0235, 0.163), (0.0262, h - 0.0012), (0.0255, h), (0.0240, h - 0.0008), (0.0205, 0.160), (0.0185, 0.148), (0.0180, 0.120)], "ceramic-navy", segments=32, angle=60, role="dynamic")
    P, C, S, F = Green(), Green(), Green(), Green(); r = random.Random(12); spots = []
    def twig(a, b, bend, r0, r1, n, crowd, seed):
        """One branch with leaves and blossom. crowd: how many flowers, denser toward its foot."""
        a, b = Vector(a), Vector(b); m = a.lerp(b, 0.5) + Vector(bend); at = lambda t: a.lerp(m, t).lerp(m.lerp(b, t), t); S.stalk([a, m, b], r0, r1, 4 if r0 < 0.002 else 5, 5 if r0 < 0.002 else 7); q = random.Random(seed)
        for i in range(crowd):
            t = 1.0 if i == 0 else q.uniform(0.30, 1.0) ** (1.0 if n else 0.8); p = at(t); d = (at(min(1, t + 0.02)) - at(t - 0.02)).normalized(); w = q.uniform(0, 6.28); x = d.orthogonal().normalized(); o = x * math.cos(w) + d.cross(x) * math.sin(w); o = (o + Vector((0, -0.25, 0.15))).normalized(); c = p + o * q.uniform(0.004, 0.012)
            for _ in range(12):
                if all((c - s).length > 0.0200 for s in spots): break
                w = q.uniform(0, 6.28); o = (x * math.cos(w) + d.cross(x) * math.sin(w) + Vector((0, -0.2, 0.1))).normalized(); p = at(q.uniform(0.25, 1)); c = p + o * q.uniform(0.004, 0.016)
            else: continue
            spots.append(c); blossom(P, C, c, o + d * 0.3, q.uniform(0.0150, 0.0185), q.randrange(999)) if t < 0.93 or i == 0 else bud(P, c, o + d, 0.010, i, 3)
        for i in range(n):
            t = q.uniform(0.35, 0.95); d = (at(min(1, t + 0.02)) - at(t - 0.02)).normalized(); s = d.cross(UP).normalized() * (1 if i % 2 else -1); l = q.uniform(0.026, 0.040); F.leaf(at(t), d * 0.6 + s, UP + d * 0.2, l, l * 0.42, OVAL, q.randrange(999), nx=1, ny=3, fold=0.25, droop=0.5, thick=0.0005, follow=True)
        return at
    M = [((0.020, 0.030, 0.562), (0.02, 0.02, 0.05)), ((-0.115, 0.010, 0.515), (-0.01, 0.0, 0.06)), ((0.150, 0.015, 0.500), (-0.01, 0.01, 0.07)), ((0.060, -0.045, 0.440), (0.0, -0.02, 0.05)), ((-0.045, -0.050, 0.420), (0.0, -0.02, 0.04)), ((0.155, -0.040, 0.375), (0.0, -0.02, 0.07)), ((-0.135, -0.020, 0.370), (0.0, -0.01, 0.07))]
    for k, (tip, bend) in enumerate(M):
        a = k * GOLD; foot = Vector((0.012 * math.cos(a), 0.012 * math.sin(a), 0.135)); at = twig(foot, tip, bend, 0.0026, 0.0011, 4, 8 if k < 3 else 9, 100 + k)
        for j in range(2): t = 0.52 + 0.22 * j; p = at(t); w = a + 2.2 * j + r.uniform(-0.4, 0.4); e = p + Vector((math.cos(w) * 0.055, math.sin(w) * 0.035 - 0.008, r.uniform(0.035, 0.060))); twig(p, e, (0, 0, -0.008), 0.0014, 0.0008, 1, 3, 200 + 10 * k + j)
    for g in (P, C, S, F): g.V = [v + Vector((-0.006, 0.014, 0)) if v.z > 0.30 else v + Vector((-0.006, 0.014, 0)) * max(0, (v.z - 0.17) / 0.13) for v in g.V]
    P.done("petals", "petal-blossom-pink"); C.done("hearts", "ceramic-cream-tall"); F.done("leaves", "leaf-silk-small"); S.done("twigs", "bark-oak")
