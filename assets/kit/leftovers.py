"""What is left on a used plate: thin smears and a few crumbs. Tidy, never disgusting."""
import random
from garagekit import *


def smear(cx, cy, z, pts, mat, seed=1, high=0.0009):
    """A flat patch with a soft, uneven outline. pts: radii all around."""
    n = 36; r = random.Random(seed); f = [r.uniform(0, 6.28) for _ in range(3)]; rad = lambda a: pts * (1 + 0.22 * math.sin(2 * a + f[0]) + 0.14 * math.sin(3 * a + f[1]) + 0.07 * math.sin(7 * a + f[2]))
    rows = [[V((cx + rad(2 * math.pi * k / n) * s * math.cos(2 * math.pi * k / n), cy + rad(2 * math.pi * k / n) * s * 0.72 * math.sin(2 * math.pi * k / n), z + h)) for k in range(n)] for s, h in ((1, 0), (0.93, high * 0.8), (0.6, high))]
    return loft(rows, mat, 60, caps=(False, True), sharp=False, role="dynamic")


def crumbs(n, spread, z, mat, seed=2, cx=0.0, cy=0.0):
    r = random.Random(seed); out = []
    for _ in range(n):
        a, d, s = r.uniform(0, 6.28), spread * r.random() ** 0.6, r.uniform(0.0008, 0.0022); o = box("crumb", (-s, -s * 0.7, 0), (s, s * 0.7, s * 1.1), mat, bevel=s * 0.3, role="dynamic"); o.data.transform(Matrix.Translation((cx + d * math.cos(a), cy + d * math.sin(a), z)) @ Matrix.Rotation(r.uniform(0, 3), 4, "Z")); out.append(o)
    return out
