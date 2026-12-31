"""A little chest of light wood: an overhanging lid of two boards, two columns of drawers with finger notches."""
from kidkit import *


def build():
    W, D, H = 0.27, 0.20, 0.24; g = "wood-pine-pale"; t = 0.010; parts = []; f = -D / 2 + 0.008; b = D / 2 - 0.004; X = W / 2 - 0.007
    for i, (a, c) in enumerate(((-W / 2, -0.0006), (0.0006, W / 2))): parts.append(board("lid", (a, -D / 2, H - 0.013), (c, D / 2, H), g, "y", 0.0016, seed=3 + i))
    parts += [board("base", (-X - 0.004, f - 0.003, 0.0), (X + 0.004, b, 0.012), g, "x", 0.0014, seed=9), board("back", (-X + t, b - 0.005, 0.012), (X - t, b - 0.001, H - 0.013), g, "z", 0.0005, seed=4)]
    for s in (-1, 1): parts.append(board("side", (min(s * X, s * (X - t)), f, 0.012), (max(s * X, s * (X - t)), b, H - 0.013), g, "z", 0.0008, seed=5 + s))
    parts.append(board("divider", (-0.004, f, 0.012), (0.004, b - 0.005, H - 0.013), g, "z", 0.0006, seed=8)); rows = [(0.012, 0.086), (0.092, 0.155), (0.161, H - 0.013)]
    for z in (0.086, 0.155):
        for s in (-1, 1): parts.append(board("rail", (0.004 if s > 0 else -X + t, f, z), (X - t if s > 0 else -0.004, b - 0.005, z + 0.006), g, "x", 0.0006, seed=int(z * 1000) + s))
    for k, s in enumerate((-1, 1)):                          # drawers: a front with a half round notch, and the box behind it
        a, c = sorted((s * 0.0050, s * (X - t - 0.001))); m = (a + c) / 2
        for j, (z0, z1) in enumerate(rows):
            z0, z1 = z0 + 0.001, z1 - 0.001; n = [(m + 0.0155 * math.cos(q), z1 - 0.0135 * math.sin(q)) for q in np.linspace(0, math.pi, 13)]; poly = [(a, z0), (c, z0), (c, z1), *n, (a, z1)]; o = extrude("front", poly, 0.009, g, "y", f + 0.0012, 0.0007, segments=1); grain(o, "x" if j % 2 else "z", 20 + 3 * j + k); parts.append(o)
            parts.append(box("inside", (a + 0.002, f + 0.0104, z0 + 0.001), (c - 0.002, f + 0.013, z1 - 0.002), "paint-brown-black", 0))
    for s in (-1, 1):
        for y in (-0.07, 0.07): parts.append(turned("peg", [(0, 0), (0.0028, 0), (0.0026, 0.0006), (0, 0.0008)], "wood-pine-walnut", 12)); place(parts[-1], (s * 0.122, y, H - 0.0002), (0, 0, 1))
    fuse("chest", parts)
