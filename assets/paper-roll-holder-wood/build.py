"""A tabletop paper roll holder of oiled wood: two sides, a wavy top board, a dowel with a roll of white paper, and a slatted tray underneath."""
from bl.common import *
from famkit import *

W = "wood-tan-natural"


def standing(name, pts, t, at, facing, seed):
    """A board cut to a shape: pts are (across, up). facing x: a side panel, facing y: a board that runs left to right."""
    o = slab(name, pts, 0, t, W, edge=0.0016, steps=2, seed=seed); m = Matrix.Rotation(math.radians(90), 4, "X"); m = Matrix.Rotation(math.radians(90), 4, "Z") @ m if facing == "x" else m; o.data.transform(Matrix.Translation(at) @ m); return o


def build():
    X, T = 0.200, 0.014; parts = []; r = random.Random(2)
    side = rounded([(-0.088, 0.0), (-0.066, 0.0), (-0.060, 0.010), (0.056, 0.010), (0.062, 0.0), (0.088, 0.0), (0.088, 0.232), (0.078, 0.240), (0.058, 0.240), (0.050, 0.222), (0.044, 0.120), (0.020, 0.066), (-0.060, 0.052), (-0.080, 0.048), (-0.088, 0.036)], [0.003, 0.004, 0.006, 0.006, 0.004, 0.003, 0.006, 0.006, 0.006, 0.02, 0.05, 0.05, 0.02, 0.010, 0.010], 4)
    for s in (-1, 1): o = standing("side", side, T, (s * X - (T if s > 0 else 0), 0, 0), "x", 3 + s); parts.append(o)
    a = X - T; rows = [(-a, 0.226), (-a + 0.110, 0.226), (-a + 0.122, 0.2252), (-a + 0.150, 0.2160), (-a + 0.162, 0.2150), (a - 0.112, 0.2150), (a - 0.100, 0.2160), (a - 0.072, 0.2252), (a - 0.060, 0.226), (a, 0.226)]
    parts.append(loft("top", [[(x, 0.0765 - q, (0.176 + h) / 2 + p) for p, q in rect(h - 0.176, 0.011, 0.0016, 2)] for x, h in rows], W, angle=30, uv_shift=(0.31, 0.62)))
    parts.append(board("back", (-a, 0.074, 0.070), (a, 0.084, 0.094), W, "x", seed=12, bevel=0.0015)); parts.append(board("front", (-a, -0.084, 0.016), (a, -0.074, 0.040), W, "x", seed=15, bevel=0.0015)); parts.append(board("rail", (-a, 0.026, 0.044), (a, 0.036, 0.062), W, "x", seed=18, bevel=0.0015))
    for i in range(5): y = -0.070 + i * 0.0205; parts.append(board("slat", (-a, y, 0.0135), (a, y + 0.0165, 0.0205), W, "x", seed=21 + i, bevel=0.0012))
    yc, zc = 0.036, 0.158; parts.append(place(turned("dowel", [(0, 0), (0.0055, 0), (0.0070, 0.0015), (0.0070, 0.4185), (0.0055, 0.420), (0, 0.420)], W, segments=16, around=True), (-0.210, yc, zc), (1, 0, 0)))
    n = 44; R = 0.0245; L = 0.330; x0 = -a + 0.004                 # the roll
    prof = [(0.0190, 0.0), (R - 0.0004, 0.0), (R, 0.0004), (R, L - 0.0004), (R - 0.0004, L), (0.0190, L), (0.0186, L - 0.001), (0.0186, 0.001), (0.0190, 0.0)]; roll = place(turned("roll", prof, "paper-white-roll", segments=n, angle=50), (x0, yc, zc), (1, 0, 0)); parts.append(roll)
    parts.append(place(turned("core", [(0.0188, 0.0006), (0.0168, 0.0006), (0.0168, L - 0.0006), (0.0188, L - 0.0006)], "cardboard-gray", segments=28, angle=50), (x0, yc, zc), (1, 0, 0)))
    for s in (-1, 1):
        for y, z in ((0.079, 0.200), (0.079, 0.082), (-0.079, 0.028)): parts.append(place(lathe("plug", [(0.0040, 0), (0.0036, 0.0007), (0, 0.0009)], "wood-russet-varnished", segments=10), (s * X, y, z), (s, 0, 0)))
    fuse("holder", parts)
