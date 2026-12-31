"""Low black bench for shoes, with an open shelf."""
from lowerkit import *


def build():
    K = "wood-brown-black"; p = [board("top", (-0.50, -0.17, 0.43), (0.50, 0.17, 0.46), K, "x", 0.003, 1), board("shelf", (-0.48, -0.16, 0.12), (0.48, 0.165, 0.138), K, "x", 0.002, 2), board("back", (-0.48, 0.155, 0.138), (0.48, 0.165, 0.43), K, "x", 0.001, 3)]
    p += [board("side", (s * 0.48 - 0.011, -0.165, 0), (s * 0.48 + 0.011, 0.167, 0.43), K, "z", 0.002, 4) for s in (-1, 0, 1)]; fuse("bench", p)
