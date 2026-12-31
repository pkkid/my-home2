"""White wire closet shelf, 1.52 m long, with a front lip and three braces. The back lies on the wall."""
from shapes import *


def build():
    M = "plastic-white"; X, D = 0.760, 0.305; p = [rod("long", [(-X, y, z), (X, y, z)], 0.0032, M, 6) for y, z in ((-0.003, 0), (-D / 2, -0.004), (-D, 0), (-D - 0.001, -0.038))]; n = 60
    p += [rod("cross", bend([(-X + 0.012 + (2 * X - 0.024) * i / n, y, z) for y, z in ((-0.001, 0.0032), (-D, 0.0032), (-D - 0.004, -0.038))], 2), 0.0016, M, 4, caps=False) for i in range(n + 1)]
    for x in (-0.66, 0, 0.66): p += [rod("brace", [(x, -D + 0.012, -0.036), (x, -0.004, -0.300)], 0.0050, M, 8), box("foot", (x - 0.012, -0.006, -0.325), (x + 0.012, 0, -0.285), M, 0.001)]
    world_uv(p[-1])
    for o in p: o["role"] = "shell"
    fuse("shelf", p)
