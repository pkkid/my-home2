"""White ceiling track with three small heads that shine on the pictures. It runs along x; the heads are aimed at a wall 0.31 in front of it (-Y). Origin: middle of the track, on the ceiling."""
from kidkit import *


def build():
    k = "enamel-white-warm"; L = 0.57; parts = [prism("track", [(-0.0205, L - 0.001, 0.0160), (-0.0195, L, 0.0172), (-0.001, L, 0.0172), (0.0, L - 0.001, 0.0165)], k, 0.001, 1), box("groove", (-L + 0.012, -0.0060, -0.0211), (L - 0.012, 0.0060, -0.0203), "rubber-black", 0)]
    for s in (-1, 1): parts.append(prism("end", [(-0.0215, 0.006, 0.0170), (-0.0200, 0.0075, 0.0185), (0, 0.0075, 0.0185)], k, 0.002, 2, center=(s * (L - 0.0065), 0)))
    parts.append(prism("feed", [(-0.0280, 0.0560, 0.0190), (-0.0260, 0.0585, 0.0215), (-0.001, 0.0585, 0.0215), (0, 0.0575, 0.0205)], k, 0.004, 3, center=(-0.42, 0)))
    for i, x in enumerate((0.473, 0.094, -0.343)):
        d = Vector((0.0, -0.31, -0.80)).normalized(); j = Vector((x, 0, -0.078)); parts.append(prism("adapter", [(-0.0400, 0.0150, 0.0090), (-0.0380, 0.0170, 0.0110), (-0.0202, 0.0170, 0.0110)], k, 0.003, 3, center=(x, 0))); parts.append(rod("stem", [(x, 0, -0.039), (x, 0, -0.072)], 0.0042, k, 10)); parts.append(turned("ball", [(0, 0.0085), (0.0060, 0.0060), (0.0085, 0), (0.0060, -0.0060), (0, -0.0085)], k, 14)); parts[-1].data.transform(Matrix.Translation(j))
        c = turned("head", [(0, -0.004), (0.0130, -0.004), (0.0165, 0.000), (0.0175, 0.006), (0.0175, 0.022), (0.0215, 0.028), (0.0285, 0.040), (0.0300, 0.066), (0.0300, 0.069), (0.0284, 0.0692), (0.0268, 0.042), (0.0190, 0.030), (0.0, 0.029)], k, 32, angle=40); place(c, j + d * 0.004, d); parts.append(c)
        for a in range(8): q = box("slot", (-0.0012, 0.0170, 0.008), (0.0012, 0.0179, 0.018), "rubber-black", 0); q.data.transform(Matrix.Rotation(a * math.pi / 4, 4, "Z")); place(q, j + d * 0.004, d); parts.append(q)
        b = lathe(f"bulb-{i + 1}", [(0.0085, 0.031), (0.0150, 0.040), (0.0235, 0.056), (0.0245, 0.060), (0.0200, 0.0625), (0, 0.0632)], "bulb-warm", segments=24, role="light"); place(b, j + d * 0.004, d)
    fuse("track", parts)
