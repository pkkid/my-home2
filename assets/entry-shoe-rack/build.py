"""Tall shoe rack: eight tiers of thin steel tubes between two tube frames."""
from shapes import *


def build():
    M = "metal-aluminum-satin"; W, D, H = 0.52, 0.145, 1.52; p = []; ends = []
    for s in (-1, 1): p.append(rod("frame", corner_path([(s * W, -D, 0.004), (s * W, -D, H), (s * W, D, H), (s * W, D, 0.004)], 0.035, 5), 0.0085, M, 10)); ends += [place(turned("foot", [(0, 0), (0.0115, 0), (0.0115, 0.022), (0, 0.022)], "plastic-charcoal-shell", 12), (s * W, y, 0)) for y in (-D, D)]
    for i in range(8):
        z = 0.10 + 0.188 * i
        for y, u in ((-D, z), (-D * 0.36, z + 0.012), (D * 0.30, z + 0.024), (D * 0.96, z + 0.036)): p.append(rod("tube", [(-W, y, u), (W, y, u)], 0.0058, M, 8))
        for s in (-1, 1): p.append(rod("arm", [(s * W, -D, z), (s * W, D, z + 0.037)], 0.0050, M, 8))
    for o in p + ends: o["role"] = "shell"
    fuse("rack", p + ends)
