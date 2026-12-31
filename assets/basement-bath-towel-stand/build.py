"""Low iron towel stand with an arched top and leaves, beige towel over it."""
from lowerkit import *
import bathkit as B


M = "iron-black-satin"


def build():
    X, p = 0.19, []; t = lambda pts, r=0.006, s=8: p.append(rod("t", pts, r, M, segments=s))
    t([(-X, 0, 0), (-X, 0, 0.74)] + [(-X * math.cos(math.pi * i / 18), 0, 0.74 + 0.20 * math.sin(math.pi * i / 18)) for i in range(1, 18)] + [(X, 0, 0.74), (X, 0, 0)], 0.0075, 10)
    for s in (-1, 1): t(bend([(s * X, -0.125, 0), (s * X, -0.095, 0.05), (s * X, 0, 0.085), (s * X, 0.095, 0.05), (s * X, 0.125, 0)], 5)); p.append(place(lathe("f", [(0, 0), (.011, 0), (.011, .006), (0, .010)], M, segments=12, role="dynamic"), (s * X, -0.125, 0)))
    t([(-X, 0, 0.74), (X, 0, 0.74)]); t([(-X, 0, 0.16), (X, 0, 0.16)]); t([(-X, -0.052, 0.70), (X, -0.052, 0.70)], 0.0065)
    for s in (-1, 1): t([(s * X, 0, 0.665), (s * X, -0.052, 0.70)], 0.005)
    t(bend([(-0.15, 0, 0.785), (-0.07, 0, 0.83), (0.02, 0, 0.80), (0.10, 0, 0.845), (0.15, 0, 0.80)], 6), 0.0035, 6)
    for x, z, a in ((-0.10, 0.835, 0.5), (-0.02, 0.86, 1.6), (0.055, 0.855, 0.9), (0.115, 0.80, -0.4), (-0.045, 0.79, -0.9), (0.02, 0.905, 1.4)):
        L, W = 0.052, 0.034; q = [(L * u - L / 2, W / 2 * w) for u, w in ((0, 0), (0.18, 0.75), (0.32, 0.5), (0.48, 1.0), (0.66, 0.5), (0.82, 0.45), (1, 0), (0.82, -0.45), (0.66, -0.5), (0.48, -1.0), (0.32, -0.5), (0.18, -0.75))]
        c, s = math.cos(a), math.sin(a); p.append(extrude("leaf", [(x + u * c - w * s, z + u * s + w * c) for u, w in q], 0.0025, M, at=-0.005, bevel=0.0005, role="dynamic"))
    fuse("stand", p); fuse("towel", B.towel("t", .33, .50, .46, (0, -.052, .70), "towel-ribbed-beige", seed=6))
