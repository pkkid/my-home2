"""A young jade cutting with round leaves in a plain orange pot."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-orange", 0.042, 0.055, 0.105, wall=0.0045, segments=52); soil(0.094, 0.0495, 3); B, S = Green(), Green(); egg = curve_of([(0, 0.16), (0.16, 0.52), (0.45, 0.94), (0.68, 1.0), (0.88, 0.72), (1, 0.14)])
    for k, (foot, top) in enumerate((((-0.006, 0.002), (-0.012, -0.004, 0.205)), ((0.014, 0.006), (0.030, 0.002, 0.160)), ((-0.022, 0.012), (-0.038, 0.012, 0.142)))):
        a = Vector((*foot, 0.088)); b = Vector(top); m = a.lerp(b, 0.5) + Vector((0.004, 0, 0.004)); at = lambda t: a.lerp(m, t).lerp(m.lerp(b, t), t); S.stalk([a, m, b], 0.0034, 0.0022, 7, 6); r = random.Random(k + 2); pairs = 6 if k == 0 else 4
        for i in range(pairs):
            t = 0.30 + 0.70 * i / (pairs - 1); p = at(t); d = (at(min(1, t + 0.05)) - at(t - 0.05)).normalized(); x = d.orthogonal().normalized(); x = x if i % 2 else d.cross(x); l = 0.030 * (0.85 + 0.25 * math.sin(math.pi * t)) * (0.62 if i == pairs - 1 else 1)
            for s in (-1, 1): B.fat(p, x * s + d * (0.35 + 0.9 * t ** 3) + Vector((0, 0, r.uniform(-0.1, 0.1))), d, l * r.uniform(0.9, 1.08), l * 0.70, 0.0052, egg, r.randrange(999), ny=7, rim=8, bend=0.30)
    B.done("leaves", "leaf-jade"); S.done("stems", "stem-green")
