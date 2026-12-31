"""Thin printed mat with a black rubber edge. The words read from the side that faces the front (-Y)."""
from bl.common import *
from tablekit import *


def build():
    W, D = 0.380, 0.210; o = slab("back", rounded([(-W, -D), (W, -D), (W, D), (-W, D)], 0.006, 3), 0.0, 0.0062, "rubber-black", edge=0.002, steps=2)
    P = np.zeros((9, 17, 3))
    for i in range(9):
        for j in range(17): x, y = -W + 0.003 + (2 * W - 0.006) * j / 16, -D + 0.003 + (2 * D - 0.006) * i / 8; P[i, j] = (x, y, 0.0066 + 0.0009 * max(0, noise.noise(Vector((x * 4, y * 5, 2)))) * min(1, (W - abs(x)) * 20, (D - abs(y)) * 20))
    uv = np.array([[((x + W), (y + D)) for x, y, _ in r] for r in P]); t = shell("print", P, "mat-welcome-gray", 0.0008, uv=uv, angle=60)
