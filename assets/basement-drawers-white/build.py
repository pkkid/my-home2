"""White plastic chest with three clear drawers."""
from lowerkit import *


def build():
    W = "plastic-white"; p = [box("top", (-0.19, -0.19, 0.58), (0.19, 0.20, 0.60), W, 0.006), box("b", (-0.185, 0.185, 0.02), (0.185, 0.195, 0.585), W, 0)] + [box("s", (s * 0.180 - 0.006, -0.185, 0), (s * 0.180 + 0.006, 0.195, 0.585), W, 0.003) for s in (-1, 1)] + [box("r", (-0.175, -0.185, z), (0.175, 0.19, z + 0.012), W, 0.002) for z in (0.02, 0.205, 0.39)]
    fuse("frame", p); q = [box("d", (-0.170, -0.196, z + 0.018), (0.170, 0.180, z + 0.165), "plastic-milky-full", 0.006) for z in (0.02, 0.205, 0.39)] + [box("h", (-0.05, -0.200, z + 0.125), (0.05, -0.192, z + 0.142), W, 0.003, role="dynamic") for z in (0.02, 0.205, 0.39)]; fuse("drawers", q)
