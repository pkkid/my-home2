"""A wooden cutting board with a groove."""
from bl.common import *
from tablekit import *


def build():
    o = slab("board", [(-0.21, -0.15), (0.21, -0.15), (0.21, 0.15), (-0.21, 0.15)], 0, 0.019, "wood-maple", edge=0.004, seed=3, steps=3); P = [o]; w, d = 0.188, 0.128
    P += [bar("groove", [(a, b, 0.0191), (c, e, 0.0191)], 0.007, 0.0006, "wood-maple-cinnamon", across=(0, 1, 0) if b == e else (1, 0, 0), r=0.0002, ease=0) for a, b, c, e in ((-w, -d, w, -d), (-w, d, w, d), (-w, -d, -w, d), (w, -d, w, d))]; fuse("board", P)
