"""Hall bath vanity: a dark teal cabinet with two stacks of three drawers and a pair of routed doors. Open on top, the counter closes it."""
from bl.common import *
from bathkit import *

P = "paint-cabinet-teal"; W, D, H, KICK = 1.22, 0.58, 0.72, 0.10; F = -D / 2 + 0.019                                                        # F: plane of the face frame
EDGE = [(0, 0, 0.0025), (0, 0.0095, 0.0025), (0.0012, 0.0125, 0.0032), (0.0040, 0.0152, 0.005), (0.0075, 0.0168, 0.007), (0.0105, 0.0190, 0.008)]        # rounded with a router, with a small step


def front(x0, x1, z0, z1, door=False):
    w, h = x1 - x0, z1 - z0; rings = list(EDGE)
    if door:                                                # a groove around a raised middle
        k = 0.052; rings += [(k, 0.0190, 0.012), (k + 0.0015, 0.0180, 0.012), (k + 0.0035, 0.0142, 0.012), (k + 0.0070, 0.0122, 0.011), (k + 0.0110, 0.0124, 0.010), (k + 0.0150, 0.0140, 0.009), (k + 0.0215, 0.0168, 0.007), (k + 0.0235, 0.0188, 0.006), (k + 0.0245, 0.0190, 0.006)]
    return panel("front", w, h, rings, P, at=((x0 + x1) / 2, F, (z0 + z1) / 2))


def build():
    b = lambda lo, hi, e=0.0015: box("part", lo, hi, P, bevel=e); X = W / 2; body = []
    for s in (-1, 1): body.append(b((s * X, F + 0.0005, KICK - 0.0), (s * (X - 0.018), D / 2, H)))
    for x0, x1 in ((-X + 0.0175, -X + 0.045), (-0.392, -0.352), (0.262, 0.302), (X - 0.045, X - 0.0175)): body.append(b((x0, F, KICK), (x1, F + 0.019, H), 0.0008))           # uprights of the face frame
    for x0, x1 in ((-X + 0.0445, -0.3915), (-0.3525, 0.2625), (0.3015, X - 0.0445)):
        for z0, z1 in ((KICK, KICK + 0.030), (H - 0.045, H)): body.append(b((x0, F + 0.0004, z0), (x1, F + 0.019, z1), 0))
        body.append(b((x0, F + 0.010, KICK + 0.029), (x1, F + 0.0185, H - 0.044), 0))
    body += [b((-X + 0.002, F + 0.072, 0), (X - 0.002, F + 0.088, KICK + 0.001), 0.001), b((-X + 0.001, F + 0.002, KICK - 0.0), (X - 0.001, D / 2 - 0.001, KICK + 0.012), 0)]
    for s in (-1, 1): body.append(b((s * (X - 0.0005), F + 0.071, 0), (s * (X - 0.018), D / 2, KICK + 0.001), 0.001))
    knobs = []
    for x0, x1 in ((-0.592, -0.379), (0.289, 0.592)):
        for z0, z1 in ((0.566, 0.690), (0.342, 0.557), (0.112, 0.333)): body.append(front(x0, x1, z0, z1)); knobs.append(((x0 + x1) / 2, (z0 + z1) / 2))
    body.append(front(-0.366, 0.276, 0.566, 0.690))
    for x0, x1, k in ((-0.366, -0.0485, -0.076), (-0.0415, 0.276, -0.014)): body.append(front(x0, x1, 0.112, 0.557, True)); knobs.append((k, 0.345))
    fuse("cabinet", body); fuse("knobs", [knob((x, F - 0.0190, z)) for x, z in knobs], "dynamic")
