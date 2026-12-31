"""Dragon tree: two thin bare canes with a loose head of long arching leaves, in a small cream pot."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-blush", 0.036, 0.043, 0.082, belly=0.002, segments=44); soil(0.072, 0.038, 4); B, C = Green(), Green()
    for k, (foot, top, n, L) in enumerate((((0.008, 0.004), (0.012, -0.004, 0.450), 32, 0.230), ((-0.012, -0.006), (-0.042, -0.014, 0.345), 22, 0.180))):
        a = Vector((*foot, 0.066)); b = Vector(top); P = smooth_line([a, a.lerp(b, 0.35) + Vector((0.008, 0.004, 0)), a.lerp(b, 0.7) + Vector((-0.004, 0, 0)), b], 12); P = [Vector(p) for p in P]; C.stalk(P, 0.0062 - 0.001 * k, 0.0046, 8, line=True); d = (P[-1] - P[-3]).normalized(); r = random.Random(3 + k)
        for i in range(n):                                     # old leaves low on the cane hang, young ones stand
            t = i / (n - 1); w = i * GOLD + r.uniform(-0.2, 0.2); o = Vector((math.cos(w), math.sin(w), 0)); el = 0.15 + 1.15 * t; at = b - d * (0.075 * (1 - t)) + o * 0.004; f = o * math.cos(el) + d * math.sin(el); l = L * r.uniform(0.85, 1.08) * (0.78 + 0.5 * t - 0.42 * t * t); B.leaf(at, f, d * math.cos(el) - o * math.sin(el), l, 0.021 * r.uniform(0.85, 1.1), STRAP, r.randrange(999), nx=1, ny=8, fold=0.28, droop=1.75 - 0.95 * t + r.uniform(-0.2, 0.2), twist=r.uniform(-0.4, 0.4), thick=0.0006, follow=True)
    B.done("leaves", "leaf-dracaena"); C.done("canes", "cane-bamboo")
