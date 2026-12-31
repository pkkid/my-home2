"""Curtain rod: two telescoping tubes, a turned neck and ball at each end, and three brackets with a cup, a set screw, and a wall plate. The origin lies on
the middle of the rod, 25 mm above its underside like the layout says; the wall is 0.09 behind it."""
from bl.common import *
from tablekit import *

M = "metal-black-powder"; Z, WALL = 0.025, 0.088


def build():
    half = 1.94; parts = []
    tube = lambda x0, x1, r: place(turned("rod", [(0, 0), (r - 0.0008, 0), (r, 0.0008), (r, x1 - x0 - 0.0008), (r - 0.0008, x1 - x0), (0, x1 - x0)], M, segments=20), (x0, 0, Z), (1, 0, 0))
    parts += [tube(-half + 0.062, 0.36, 0.0125), tube(0.36, half - 0.062, 0.0108)]
    knob = [(0.0125, 0), (0.0150, 0.001), (0.0150, 0.006), (0.0120, 0.008), (0.0095, 0.012), (0.0095, 0.016), (0.0135, 0.018), (0.0135, 0.020)] + [(0.0215 * math.sin(a), 0.0415 - 0.0215 * math.cos(a)) for a in (math.radians(d) for d in range(38, 181, 13))]
    knob[-1] = (0, 0.063)
    for s in (-1, 1): parts.append(place(turned("finial", [(0, 0)] + knob, M, segments=24), (s * (half - 0.063), 0, Z), (s, 0, 0)))
    for x in (-1.90, -0.06, 1.77):
        r = 0.0125 if x < 0.36 else 0.0108; cup = [Vector((x, (r + 0.0025) * math.cos(a), Z + (r + 0.0025) * math.sin(a))) for a in (math.radians(d) for d in range(195, 366, 17))]
        parts.append(bar("cup", cup, 0.020, 0.0032, M, across=(1, 0, 0), r=0.0010, corner=1, ease=0.0006, seed=2)); parts.append(bar("arm", [(x, 0, Z - r - 0.0040), (x, WALL * 0.5, Z - r - 0.0040), (x, WALL - 0.002, Z - r - 0.0040)], 0.020, 0.0050, M, r=0.0012, corner=1, ease=0.0005))
        parts.append(box("plate", (x - 0.0115, WALL - 0.0042, Z - 0.085), (x + 0.0115, WALL, Z + 0.0050), M, bevel=0.0014))
        for z in (Z - 0.074, Z - 0.034): parts.append(screw((x, WALL - 0.0042, z), (0, -1, 0), 0.0042))
        parts.append(place(turned("set-screw", [(0, 0), (0.0022, 0), (0.0022, 0.006), (0.0055, 0.0065), (0.0060, 0.0085), (0.0055, 0.0125), (0, 0.0130)], M, segments=12), (x, -r - 0.0030, Z + 0.001), (0, -1, 0)))
    fuse("curtain-rod", parts)
