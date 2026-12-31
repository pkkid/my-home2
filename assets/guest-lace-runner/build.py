"""Ivory crocheted runner with a fringe, on the tall chest."""
from lowerkit import *


def build():
    """Lies on the chest z=0 is the top of the chest."""
    M = "fabric-linen-cream"; W = 0.445; n = 40; rows = []; R = 0.008
    for y in np.linspace(-0.17, 0.17, 12):
        w = 0.0012 * math.sin(y * 60); rows.append([(-W, y, 0.0024 + w * 0.3)] if False else [(x, y + 0.002 * math.sin(x * 40), 0.0026) for x in np.linspace(-W, W, n)])
    o = sheet("runner", rows, M, thick=0.0018); p = [o]; r = random.Random(2)
    for s in (-1, 1):
        for i in range(48): y = -0.165 + 0.33 * i / 47; p.append(rod("fringe", [(s * (W - 0.002), y, 0.0016), (s * (W + 0.004), y + r.uniform(-.003, .003), 0.0018)], 0.0011, M, segments=5, role="shell"))
    fuse("runner", p)
