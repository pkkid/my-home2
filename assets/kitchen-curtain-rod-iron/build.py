"""A short black rod with ball ends on two brackets. The origin is on the axis of the rod; the wall is 0.082 behind."""
from bl.common import *
from tablekit import *


def build():
    M, Wl, L = "metal-black-powder", 0.082, 0.41; P = [rod("rod", [(-L, 0, 0), (L, 0, 0)], 0.0085, M, 16)]
    for s in (-1, 1):
        P.append(place(turned("ball", [(0, -0.004), (0.0110, -0.004), (0.0110, 0.004), (0.0075, 0.007), (0.0130, 0.012), (0.0165, 0.020), (0.0150, 0.029), (0.0085, 0.035), (0, 0.037)], M, segments=20), (s * L, 0, 0), (s, 0, 0))); x = s * (L - 0.018)
        P += [rod("arm", [(x, 0, -0.006), (x, Wl - 0.003, -0.006)], 0.0050, M, 10), place(turned("rose", [(0, 0), (0.020, 0), (0.020, 0.003), (0.012, 0.006), (0, 0.006)], M, segments=20), (x, Wl, -0.006), (0, -1, 0))]
    world_uv(fuse("rod", P))
