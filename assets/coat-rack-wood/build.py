"""A dark brown board with four small black double hooks. No lettering."""
from garagekit import *


def build():
    w, h = 0.75, 0.20; z0 = -h / 2 + 0.024; parts = [board((-w / 2, -0.017, z0), (w / 2, 0, h / 2), "wood-walnut-espresso", "x", (0.21, 0.63), 0.0014)]; fuse("board", parts, "shell"); M = "metal-black-powder"; kw = dict(role="dynamic"); p = []; f = -0.017
    for x in (-0.255, -0.085, 0.085, 0.255):
        z = z0 + 0.020; p.append(plate(rrect(x - 0.0085, z - 0.024, x + 0.0085, z + 0.026, 0.0080, 5), 0.0028, M, 0.0010, "xz", f - 0.0028, **kw)); p += [screw((x, f - 0.0028, z + 0.0165), (0, -1, 0), 0.0036, M)]
        p.append(pipe([(x, f - 0.001, z - 0.006), (x, f - 0.0120, z - 0.030), (x, f - 0.0200, z - 0.030), (x, f - 0.0200, z - 0.010)], 0.0030, M, bend=0.0095, segments=10, steps=6, **kw)); p.append(turned([(0, 0), (0.0028, 0.0004), (0.0043, 0.0030), (0.0040, 0.0058), (0.0022, 0.0074), (0, 0.0078)], (x, f - 0.0200, z - 0.0115), (0, 0, 1), M, 12, **kw))
        p.append(pipe([(x, f - 0.001, z + 0.006), (x, f - 0.0100, z + 0.004), (x, f - 0.0150, z + 0.013)], 0.0028, M, bend=0.006, segments=10, steps=5, **kw)); p.append(turned([(0, 0), (0.0028, 0.0004), (0.0040, 0.0028), (0.0036, 0.0054), (0.0020, 0.0066), (0, 0.0070)], (x, f - 0.0144, z + 0.0117), (0, -0.45, 0.9), M, 12, **kw))
    fuse("hooks", p, "dynamic")
