"""Cloth peonies in yellow, gold, and dark navy with blush buds and dark leaves, in a plain cream cylinder vase."""
from bl.common import *
from silk import *


def build():
    h = 0.185; turned("vase", [(0, 0.0004), (0.034, 0.0004), (0.0362, 0.0022), (0.0372, 0.010), (0.0385, 0.090), (0.0392, h - 0.004), (0.0388, h - 0.0008), (0.0376, h), (0.0362, h - 0.0010), (0.0355, h - 0.006), (0.0345, 0.120)], "ceramic-cream-tall", segments=44, angle=50, role="dynamic")
    P, S, F = Green(), Green(), Green(); mouth = lambda a, k=0.022: Vector((k * math.cos(a), k * math.sin(a), h - 0.03))
    B = [((0.030, -0.052, 0.352), (0.25, -0.72, 0.62), 0.056, 0, 3, 28), ((-0.058, -0.072, 0.288), (-0.35, -0.90, 0.35), 0.052, 1, 7, 26), ((0.070, -0.050, 0.272), (0.60, -0.75, 0.20), 0.055, 2, 11, 24), ((-0.100, -0.010, 0.330), (-0.85, -0.25, 0.50), 0.052, 2, 17, 22), ((-0.012, 0.045, 0.372), (-0.10, 0.45, 0.90), 0.052, 0, 23, 22), ((0.080, 0.045, 0.330), (0.75, 0.40, 0.50), 0.052, 1, 29, 20)]
    for at, ax, R, cell, seed, n in B: at, ax = Vector(at), Vector(ax).normalized(); S.stalk([mouth(math.atan2(at.y, at.x)), Vector((at.x * 0.35, at.y * 0.35, h + 0.05)), at - ax * 0.05, at], 0.0022, 0.0020, 6, 8); peony(P, at, ax, R, cell, seed, n)
    for at, ax, seed in (((-0.128, -0.052, 0.262), (-0.85, -0.45, 0.2), 1), ((0.118, -0.020, 0.300), (0.9, -0.2, 0.4), 2), ((-0.050, -0.020, 0.392), (-0.3, -0.3, 1), 3)): at = Vector(at); e, d = S.stalk([mouth(math.atan2(at.y, at.x)), Vector((at.x * 0.45, at.y * 0.45, h + 0.06)), at], 0.0018, 0.0014, 5, 7); bud(P, e, ax, 0.034, seed, cell=3)
    r = random.Random(5)
    for k in range(9): a = k * GOLD + 0.5; R = r.uniform(0.085, 0.112); z = h + r.choice((0.030, 0.075, 0.130)) + r.uniform(-0.012, 0.012); spray(F, S, mouth(a, 0.026), (R * math.cos(a), R * math.sin(a) * 0.92, z), 3, 0.068, 0.60, 40 + k, clear=[(Vector(b[0]) + Vector(b[1]).normalized() * 0.012, 0.050) for b in B])
    P.done("petals", "petal-silk-mixed"); F.done("leaves", "leaf-silk-dark"); S.done("stems", "stem-green")
