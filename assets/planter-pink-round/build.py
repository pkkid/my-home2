"""Magenta plastic garden pot with a stepped rim and thin ribs, planted with white daisies."""
from bl.common import *
from planting import *


def build():
    m, h = "plastic-magenta-pot", 0.260; p = [turned("pot", [(0, 0.004), (0.088, 0.004), (0.090, 0.0), (0.0945, 0.0), (0.0965, 0.0030), (0.1010, 0.0340), (0.1022, 0.0355), (0.1210, h - 0.0560), (0.1228, h - 0.0545), (0.1310, h - 0.0520), (0.1322, h - 0.0500), (0.1370, h - 0.0060), (0.1390, h - 0.0050), (0.1400, h - 0.0030), (0.1390, h - 0.0008), (0.1370, h), (0.1350, h - 0.0010), (0.1300, h - 0.0400), (0.1240, h - 0.0600)], m, 72)]
    for z, r in ((0.075, 0.1053), (0.083, 0.1060)): p.append(turned("rib", [(r - 0.0010, z - 0.0016), (r + 0.0008, z - 0.0006), (r + 0.0009, z + 0.0006), (r - 0.0006, z + 0.0016)], m, 72))
    fuse("pot", p); soil(ring(0.1315), h - 0.030, seed=6); daisies(0.116, 27, 17, z=h - 0.026)
