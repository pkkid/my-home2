"""White dryer hood: a square wall plate, a wide cowl open at the bottom, and a flap inside. The back is at y=0, the origin in the middle."""
from bl.common import *
from porchkit import *


def build():
    m = "enamel-white-outdoor"; p = [prism("plate", [(0, 0.0995, 0.0995, 0.006), (0.0060, 0.0995, 0.0995, 0.006), (0.0085, 0.0965, 0.0965, 0.005), (0.0100, 0.0800, 0.0800, 0.005)], m, wall=True)]
    side = [(-0.0090, 0.066), (-0.030, 0.063), (-0.052, 0.050), (-0.068, 0.028), (-0.077, 0.000), (-0.0790, -0.030), (-0.0795, -0.062)]; o = bend([(y, z, 0) for y, z in side], 3); T = 0.0024; w = 0.066
    inn = []
    for i, q in enumerate(o): d = (o[min(i + 1, len(o) - 1)] - o[max(i - 1, 0)]).normalized(); inn.append(q + Vector((-d.y, d.x, 0)) * -T if Vector((-d.y, d.x, 0)).x < 0 else q + Vector((-d.y, d.x, 0)) * T)
    p.append(extrude("cowl", [(q.x, q.y) for q in o] + [(q.x, q.y) for q in inn[::-1]], 2 * w, m, axis="x", at=-w, bevel=0.0, angle=40))
    for s in (-1, 1): x0, x1 = sorted((s * w, s * (w + 0.0030))); p.append(extrude("cheek", [(q.x, q.y) for q in o] + [(-0.0090, -0.062)], x1 - x0, m, axis="x", at=x0, bevel=0.0009))
    p.append(place(turned("throat", [(0.0500, 0.009), (0.0500, 0.026), (0.0480, 0.026), (0.0480, 0.012), (0, 0.012)], "plastic-black-matte", 36), (0, 0, 0.004), (0, -1, 0))); p.append(slab("flap", [(-0.0280, 0.058), (-0.0300, 0.058), (-0.0420, -0.052), (-0.0400, -0.052)], -0.0600, 0.0600, m, (1, 0, 0), 2, bevel=0.0005))
    for x in (-0.086, 0.086):
        for z in (-0.086, 0.086): p += screw((x, -0.0088, z), (0, -1, 0), 0.0040, "metal-aluminum-satin", cross=True, role="shell")
    fuse("vent", p)
