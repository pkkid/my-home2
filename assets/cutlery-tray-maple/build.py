"""A thin maple tray for a drawer: large and small forks, knives, large and small spoons side by side, handles to the front. It is shorter than the drawer, so that the front stays free."""
from tableware import *


W, D, T = 0.375, 0.285, 0.005


def scaled(parts, k):
    for o in parts if isinstance(parts, list) else [parts]: o.data.transform(Matrix.Diagonal((k, k, k, 1)))
    return parts


def build():
    M = "wood-maple"; z = 0.004; w = W / 2; d = D / 2; k = [box("tray", (-w, -d, 0), (w, d, z), M, bevel=0.0008, role="dynamic")]
    k += [box("side", (s * w, -d, z), (s * (w - T), d, 0.030), M, bevel=0.0012, role="dynamic") for s in (-1, 1)] + [box("end", (-w + T, s * d, z), (w - T, s * (d - T), 0.030), M, bevel=0.0012, role="dynamic") for s in (-1, 1)] + [box("wall", (x - T / 2, -d + T, z), (x + T / 2, d - T, 0.027), M, bevel=0.0012, role="dynamic") for x in (-0.1095, -0.0365, 0.0365, 0.1095)]
    fuse("tray", k, "dynamic"); r = random.Random(4); P = []
    small = lambda make: lambda: scaled(make(), 0.8)
    for x, make, high, n, y in ((-0.146, small(fork), 0.0040, 4, 0.078), (-0.073, fork, 0.0042, 6, 0.10), (0.0, knife, 0.0045, 6, 0.112), (0.073, spoon, 0.0042, 5, 0.095), (0.146, small(spoon), 0.0040, 4, 0.074)):
        for i in range(n): P.append(lay(make(), (x + (i % 2 - 0.5) * (0.026 if make is not knife else 0.022) + r.uniform(-0.002, 0.002), y + r.uniform(-0.006, 0.004), z + high * (i // 2) * 1.35 + (i % 2) * 0.0006), -90 + r.uniform(-2.5, 2.5)))
    fuse("cutlery", P, "dynamic")
