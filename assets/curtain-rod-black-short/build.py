"""A plain black rod on two brackets. The origin is on the middle of the rod, 15 mm below its axis; the wall is 0.082 behind."""
from famkit import *


def build():
    M, Z, W = "metal-black-powder", 0.015, 0.082; parts = []; L = 1.005
    parts.append(rod("rod", [(-L + 0.030, 0, Z), (L - 0.030, 0, Z)], 0.0125, M, segments=20))
    for s in (-1, 1):
        parts.append(place(turned("cap", [(0, -0.004), (0.0125, -0.004), (0.0165, -0.002), (0.0172, 0.001), (0.0172, 0.026), (0.0155, 0.0295), (0, 0.0305)], M, segments=24), (s * (L - 0.030), 0, Z), (s, 0, 0))); x = s * 0.930
        cup = [(x, 0.0150 * math.cos(a), Z + 0.0150 * math.sin(a)) for a in (math.radians(d) for d in range(190, 361, 17))]; parts.append(bar("cup", cup, 0.016, 0.0030, M, r=0.001, corner=1, ease=0.0006)); parts.append(bar("arm", [(x, 0, Z - 0.0165), (x, W - 0.002, Z - 0.0165)], 0.016, 0.0050, M, r=0.0012, corner=1, ease=0.0005)); parts.append(box("plate", (x - 0.012, W - 0.0035, Z - 0.036), (x + 0.012, W, Z + 0.024), M, bevel=0.001)); parts += [screw((x, W - 0.0035, z), (0, -1, 0), 0.0035) for z in (Z - 0.029, Z + 0.017)]
    fuse("rod", parts)
