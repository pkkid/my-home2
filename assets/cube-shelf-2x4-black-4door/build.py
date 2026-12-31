"""Cube shelf with doors in the two upper rows."""
from cubes import *


def build():
    size = (0.77, 0.39, 1.47); parts, at = unit(2, 4, size); metal = []
    for r in (0, 1):
        for c in (0, 1): x, z = at(c, r); p, m = insert(x, z, size[1], 11 * r + c + 1, (0.118, -0.118)[c]); parts += p; metal += m      # knobs near the middle of the unit
    fuse("shelf", parts); fuse("knobs", metal)
