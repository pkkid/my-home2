"""Flat black weight bench."""
from lowerkit import *


def build():
    V = "vinyl-black"; p = [cushion("pad", rounded([(-0.55, -0.135), (0.55, -0.135), (0.55, 0.135), (-0.55, 0.135)], 0.03, 5), 0.385, 0.450, V, edge=0.022, crown=0.004)]; p.append(box("board", (-0.52, -0.11, 0.372), (0.52, 0.11, 0.3865), "plywood-fir", 0.002))
    p += [steel([(-0.42, 0, 0.345), (0.42, 0, 0.345)], 0.05, 0.05, across=(0, 1, 0))]
    for s in (-1, 1): p += [steel([(s * 0.36, 0, 0.340), (s * 0.485, 0, 0.045)], 0.05, 0.05, across=(0, 1, 0)), steel([(s * 0.49, -0.20, 0.025), (s * 0.49, 0.20, 0.025)], 0.05, 0.048, across=(1, 0, 0))] + [box("cap", (s * 0.49 - 0.028, y - 0.012, 0), (s * 0.49 + 0.028, y + 0.012, 0.052), "rubber-black", 0.004) for y in (-0.198, 0.198)]
    fuse("bench", p)
