"""Snake plant (Dracaena trifasciata): stiff banded straps that rise straight from the soil, in a black pot with raised diamonds."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-black-dimple", 0.088, 0.125, 0.215, wall=0.008, belly=0.008, segments=60, role="shell"); soil(0.186, 0.114, 9, role="shell"); B = Green(); r = random.Random(12); n = 13
    for k in range(n): a = k * GOLD + 0.4; t = math.sqrt((k + 0.4) / n); out = Vector((math.cos(a), math.sin(a), 0)); l = r.uniform(0.34, 0.46) * (1.02 - 0.38 * t); f = UP + out * (0.04 + 0.20 * t) + Vector((r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), 0)); B.leaf(out * 0.066 * t + UP * 0.182, f, out + Vector((r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), 0)), l, r.uniform(0.044, 0.056), STRAP, r.randrange(999), nx=3, ny=12, fold=0.42, droop=r.uniform(-0.10, 0.14), twist=r.uniform(-0.7, 0.7), wave=0.03, ripples=3, thick=0.0028, follow=True)
    B.done("leaves", "leaf-snake-plant", role="shell")
