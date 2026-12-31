"""A hanging bunch of white cloth orchids that hides the post of a shelf: a short wired stem hooks over the edge, and the blossoms fall in a full cluster that narrows
to buds. Height 0 is the top of the shelf it hangs from, and its back (+y) lies against the post, which leans forward by 5.4 degrees."""
from bl.common import *
from silk import *


def build():
    P, C, S, F = Green(), Green(), Green(), Green(); r = random.Random(6); spots = []; L = 0.330
    S.stalk([(0.004, 0.060, 0.003), (0.002, 0.030, 0.0045), (0, 0.010, 0.010), (0, -0.010, 0.012), (0, -0.026, 0.002), (0, -0.032, -0.030)], 0.0024, 0.0022, 7, 12)
    for k in range(5): a = k * 1.2566; S.stalk([(0, -0.030, -0.015), (0.018 * math.cos(a), -0.034 + 0.010 * math.sin(a), -0.10), (0.014 * math.cos(a + 0.6), -0.034 + 0.010 * math.sin(a + 0.6), -L * 0.92)], 0.0016, 0.0009, 5, 7)
    tries = 0
    while len(spots) < 84 and tries < 9000:                    # rows of flowers all around but not toward the post
        tries += 1; t = r.random() ** 0.95; a = r.uniform(-2.75, -0.39) if r.random() < 0.72 else r.uniform(-3.7, 0.56); wide = 0.052 * (math.sin(math.pi * min(1, 0.22 + 0.70 * t)) ** 0.6) * (1 - 0.35 * t ** 3); c = Vector((wide * 1.12 * math.cos(a), -0.034 + wide * 0.80 * math.sin(a), 0.020 - L * t))
        if c.y > 0.004 or any((c - s).length < 0.0245 for s in spots): continue
        spots.append(c); out = Vector((math.cos(a), math.sin(a), -0.30 - 0.25 * t)); core = Vector((c.x * 0.15, -0.034, c.z + 0.020)); S.stalk([core, c], 0.0008, 0.0008, 3, 1)
        if t > 0.90: bud(P, c, out + UP * -1.2, 0.016, len(spots), 3); continue
        n = out.normalized(); x = n.cross(UP).normalized(); y = x.cross(n); y = y if y.z > 0 else -y; R = r.uniform(0.029, 0.034) * (1 - 0.22 * t); tw = r.uniform(-0.35, 0.35)
        for i, (w, l, b) in enumerate(((1.57, 0.92, 0.70), (-0.95, 0.90, 0.64), (-2.19, 0.90, 0.64), (0.18, 1.0, 1.18), (2.96, 1.0, 1.18))): w += tw; o = x * math.cos(w) + y * math.sin(w); lift = 0.24 if i > 2 else 0.06; petal(P, c + n * (0.0014 if i > 2 else 0) + o * 0.001, o * math.cos(lift) + n * math.sin(lift), n * math.cos(lift) - o * math.sin(lift), R * l, R * b, r.randrange(4), r.randrange(9999), 2, 2 if i < 3 else 3, cup=0.20, bend=0.65, ruffle=0.04, neck=0.30, dome=0.34)
        d = -y * math.cos(tw) + x * math.sin(tw); C.stalk([c, c + n * 0.005 + d * 0.004, c + n * 0.007 + d * 0.010], 0.0026, 0.0014, 5, 2)
    for k in range(8): x, z = 0.026 * math.cos(k * GOLD) * r.uniform(0.4, 1), -L * (0.93 + 0.09 * r.random()); q = Vector((x, -0.034 + 0.018 * math.sin(k * GOLD), z)); S.stalk([(x * 0.3, -0.034, -L * 0.86), (x * 0.9, q.y, -L * 0.90), q], 0.0008, 0.0006, 4, 3); bud(P, q, (x * 8, (q.y + 0.034) * 8, -1), 0.014, k, 3)
    for k, a in enumerate((-2.9, -0.25, -1.9, -1.1)): o = Vector((math.cos(a), math.sin(a) * 0.8, 0.15)); F.leaf((0, -0.028, 0.004), o, UP, 0.075, 0.026, OVAL, k, nx=2, ny=6, fold=0.2, droop=1.3, thick=0.0008, follow=True)
    for g in (P, C, S): g.V = [Vector((v.x, v.y + 0.0944 * min(0, v.z), v.z)) for v in g.V]      # the posts of the shelf lean, and the bunch hangs in front of them
    P.done("petals", "petal-orchid-white"); C.done("lips", "ceramic-cream-tall"); F.done("leaves", "leaf-silk-dark"); S.done("stems", "stem-green")
