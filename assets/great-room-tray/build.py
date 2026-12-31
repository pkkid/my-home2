"""Oval cream tray with a low rim and two gold handles."""
from shapes import *


def build():
    n = 56; a, b = .150, .115; C = "paint-furniture-cream"; R = lambda e, z: [((a + e) * math.cos(2 * math.pi * k / n), (b + e) * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    o = loft("tray", [R(-.006, 0), R(-.001, .001), R(0, .004), R(0, .036), R(-.0015, .038), R(-.0055, .038), R(-.007, .036), R(-.007, .008), R(-.010, .006)], C, seed=2, angle=35); world_uv(o)
    p = []
    for s in (-1, 1):
        x = s * (a - .003); p.append(rod("handle", corner_path([(x, -.045, .034), (x + s * .004, -.045, .062), (x + s * .004, .045, .062), (x, .045, .034)], .012, 5), .0035, "metal-brass-satin", 8))
    fuse("handles", p)
