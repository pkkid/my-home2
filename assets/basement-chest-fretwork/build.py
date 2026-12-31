"""Dark chest with carved fretwork over its doors, on tapered legs."""
from lowerkit import *


W = "wood-mahogany-dark" if (ROOT / "materials/wood-mahogany-dark").exists() else "wood-espresso-red"


def lattice(x0, x1, z0, z1, at, cols, rows, side=False):
    """Circles that overlap by half, in a frame, a little in front of the panel."""
    out = []; cw, ch = (x1 - x0) / cols, (z1 - z0) / rows; P = lambda u, v, d: (u, at - d, v) if not side else (at + d, u, v)
    for i in range(cols * 2 - 1):
        for j in range(rows * 2 - 1):
            if (i + j) % 2: continue
            cx, cz = x0 + cw * (i + 1) / 2, z0 + ch * (j + 1) / 2; out.append(rod("o", [P(cx + cw * 0.5 * math.cos(2 * math.pi * k / 16), cz + ch * 0.5 * math.sin(2 * math.pi * k / 16), 0.005) for k in range(16)], 0.0042, W, segments=5, closed=True))
    return out


def build():
    X, F, K, H = 0.475, -0.225, 0.225, 0.74; p = [board("top", (-X, F, H - 0.030), (X, K, H), W, "x", 0.010, 1), board("under", (-X + 0.014, F + 0.014, H - 0.052), (X - 0.014, K - 0.004, H - 0.030), W, "x", 0.004, 2)]
    a, f, k = X - 0.030, F + 0.030, K - 0.012; z0, z1 = 0.150, H - 0.052
    p += [board("side", (s * (a - 0.006) - 0.006, f + 0.012, z0), (s * (a - 0.006) + 0.006, k, z1), W, "z", 0.001, 4) for s in (-1, 1)] + [board("front", (-a + 0.01, f + 0.014, z0), (a - 0.01, f + 0.026, z1), W, "z", 0.001, 6), board("back", (-a + 0.01, k - 0.010, z0), (a - 0.01, k, z1), W, "x", 0, 7), board("floor", (-a, f + 0.012, z0 - 0.022), (a, k, z0), W, "x", 0.004, 8)]
    for sx in (-1, 1):
        for y, q in ((f, 1), (k - 0.036, 0)): x = sx * (a - 0.018); p.append(loft("leg", [[(x + u * s, y + 0.018 + v * s, z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, s in ((0, 0.011), (0.13, 0.019), (z1, 0.019))], W, seed=9 + sx + q))
    fr = lambda x0, x1, z0, z1: [board("st", (x0, f, z0), (x0 + 0.026, f + 0.016, z1), W, "z", 0.003, 11), board("st", (x1 - 0.026, f, z0), (x1, f + 0.016, z1), W, "z", 0.003, 12), board("r", (x0 + 0.026, f, z0), (x1 - 0.026, f + 0.016, z0 + 0.026), W, "x", 0.003, 13), board("r", (x0 + 0.026, f, z1 - 0.026), (x1 - 0.026, f + 0.016, z1), W, "x", 0.003, 14)]
    for x0, x1 in ((-a + 0.038, -0.002), (0.002, a - 0.038)): p += fr(x0, x1, z0 + 0.004, z1 - 0.004) + lattice(x0 + 0.028, x1 - 0.028, z0 + 0.032, z1 - 0.032, f + 0.014, 4, 4)
    for s in (-1, 1): p.append(place(turned("k", [(0.004, 0), (0.004, 0.008), (0.010, 0.013), (0.010, 0.018), (0, 0.022)], "metal-bronze-dark", segments=16, role="dynamic"), (s * 0.016, f, 0.45), (0, -1, 0)))
    for s in (-1, 1): p += [o for o in lattice(f + 0.060, k - 0.060, z0 + 0.032, z1 - 0.032, s * a - (0 if s > 0 else 0.010), 3, 4, side=True)]
    fuse("chest", p)
