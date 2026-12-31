"""A small tuft of soft grass in a plain lime green pot."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-lime", 0.046, 0.048, 0.092, wall=0.0045, segments=48); soil(0.080, 0.043, 2); B = Green(); r = random.Random(5); n = 120; blade = curve_of([(0, 0.8), (0.4, 1.0), (0.8, 0.5), (1, 0.03)])
    for i in range(n): t = math.sqrt((i + 0.5) / n); a = i * GOLD; o = Vector((math.cos(a), math.sin(a), 0)); el = 1.52 - 0.45 * t + r.uniform(-0.12, 0.12); L = r.uniform(0.070, 0.105) * (1.05 - 0.2 * t); B.leaf(o * 0.036 * t + UP * 0.077, o * math.cos(el) + UP * math.sin(el), UP * math.cos(el) - o * math.sin(el), L, 0.0036 * r.uniform(0.8, 1.15), blade, r.randrange(999), nx=1, ny=5, fold=0.5, droop=0.2 + 0.55 * t + r.uniform(-0.1, 0.3), twist=r.uniform(-0.5, 0.5), thick=0.0005, follow=True)
    B.done("blades", "leaf-grass-soft")
