"""Rustic board with softly worn edges on two black steel brackets. Origin: middle of the board's back edge at the wall, underside of the board."""
from cubes import *


def build():
    n = 30; t = 0.020; rings = []
    for i in range(n + 1):                                     # the front edge is not quite straight
        x = -0.24 + 0.48 * i / n; q = -0.0022 + 0.0030 * noise.noise(Vector((x * 11, 3.1, 0))) + 0.0014 * noise.noise(Vector((x * 34, 1.7, 0))); e = 0.0016 if i in (0, n) else 0
        rings.append([(x, y, z) for y, z in ((-0.0002, 0.0012 + e), (-0.0012, 0.0002 + e), (-0.1180 - q + e, 0.0002 + e), (-0.1196 - q + e, 0.0020 + e), (-0.1200 - q + e, t * 0.5), (-0.1192 - q + e, t - 0.0030 - e), (-0.1170 - q + e, t - 0.0006 - e), (-0.0012, t - e), (-0.0002, t - 0.0012 - e))])
    o = loft("board", rings, "wood-walnut-warm", seed=3, angle=40); parts = []
    for s in (-1, 1):
        x = s * 0.150; w = 0.0125
        parts.append(bar("bracket", round_corners([(x, -0.0026, -0.095), (x, -0.0026, -0.0022), (x, -0.105, -0.0022)], 0.006, 4), 0.025, 0.004, "metal-black-powder", across=(1, 0, 0), r=0.0006, corner=1, ease=0.0006))
        for z in (-0.080, -0.055): parts.append(screw((x, -0.0046, z), (0, -1, 0), 0.0042))
    fuse("brackets", parts)
