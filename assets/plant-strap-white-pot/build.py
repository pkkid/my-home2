"""A clump of narrow dark straps that arch over, in a white pot joined to its saucer."""
from bl.common import *
from potted import *


def build():
    turned("pot", [(0, 0.0004), (0.052, 0.0004), (0.0545, 0.0022), (0.0560, 0.020), (0.0565, 0.0265), (0.0555, 0.0280), (0.0540, 0.0268), (0.0530, 0.012), (0.0445, 0.012), (0.0455, 0.030), (0.0525, 0.118), (0.0545, 0.1190), (0.0555, 0.1210), (0.0560, 0.1360), (0.0552, 0.1385), (0.0535, 0.1392), (0.0518, 0.1380), (0.0508, 0.1340), (0.0480, 0.100)], "ceramic-white-satin", segments=48, angle=40, role="dynamic")
    soil(0.124, 0.0495, 9); B = Green(); r = random.Random(8); n = 38
    for i in range(n):
        t = math.sqrt((i + 0.5) / n); a = i * GOLD + r.uniform(-0.25, 0.25); o = Vector((math.cos(a), math.sin(a) * 0.9, 0)); el = 1.50 - 0.48 * t + r.uniform(-0.08, 0.08); f = o * math.cos(el) + UP * math.sin(el); L = r.uniform(0.150, 0.205) * (1.06 - 0.22 * t); B.leaf(o * 0.024 * t + UP * 0.120, f, UP * math.cos(el) - o * math.sin(el), L, 0.0165 * r.uniform(0.85, 1.12), STRAP, r.randrange(999), nx=1, ny=8, fold=0.34, droop=0.30 + 0.75 * t + r.uniform(-0.15, 0.25), twist=r.uniform(-0.35, 0.35), thick=0.0007, follow=True)
    B.done("leaves", "leaf-strap-dark")
