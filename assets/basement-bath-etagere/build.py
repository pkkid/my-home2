"""Black metal shelf that stands over the toilet, with arched tops."""
from lowerkit import *


M = "iron-black-satin"


def build():
    X, Y, R = 0.30, 0.115, 0.0085; p = []; t = lambda pts, r=R, s=10: p.append(rod("t", pts, r, M, segments=s))
    for sx in (-1, 1):
        x = sx * X; t([(x, -Y, 0.0), (x, -Y, 1.50)] + [(x, -Y * math.cos(math.pi * i / 12), 1.50 + 0.085 * math.sin(math.pi * i / 12)) for i in range(1, 12)] + [(x, Y, 1.50), (x, Y, 0.0)])
        for z in (0.30, 0.62, 1.33): t([(x, -Y, z), (x, Y, z)], 0.0055, 8)
        t([(x, -0.0 + 0.036 * (1 - k / 22) * math.cos(k * 0.45), 1.33 + 0.07 + 0.045 * (1 - k / 22) * math.sin(k * 0.45)) for k in range(20)], 0.0038, 7)
        for y in (-Y, Y): p.append(place(lathe("foot", [(0, 0), (0.012, 0), (0.0125, 0.012), (0.009, 0.014)], M, segments=14, role="dynamic"), (x, y, 0)))
    t([(-X * 0.80, Y, 1.44)] + [(-X * 0.80 * math.cos(math.pi * i / 20), Y, 1.50 + 0.27 * math.sin(math.pi * i / 20)) for i in range(21)] + [(X * 0.80, Y, 1.44)], 0.007); t([(-X, Y, 0.10), (X, Y, 0.10)], 0.0055, 8); t([(-X, Y, 0.55), (X, Y, 0.55)], 0.0055, 8)
    for z in (0.90, 1.18, 1.45):
        for y in (-Y, Y): t([(-X, y, z), (X, y, z)], 0.006, 8)
        for sx in (-1, 1): t([(sx * X, -Y, z), (sx * X, Y, z)], 0.006, 8)
        for i in range(13): y = -Y + 2 * Y * (i + 0.5) / 13; t([(-X, y, z + 0.001), (X, y, z + 0.001)], 0.0026, 5)
        for q in (-0.15, 0.15): t([(q, -Y, z - 0.004), (q, Y, z - 0.004)], 0.0035, 6)
        t([(-X, Y, z + 0.055), (X, Y, z + 0.055)], 0.0045, 7)
    fuse("shelf", p)
