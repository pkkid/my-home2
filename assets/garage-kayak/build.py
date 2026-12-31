"""Kayak in a black cover, hanging in pink straps from pulleys at the ceiling."""
from lowerkit import *
from mathutils import noise


def build():
    """z=0 is the ceiling. The boat lies along x, 0.45 below it."""
    n, m, L = 60, 28, 1.95; rings = []
    for i in range(n + 1):
        u = -1 + 2 * i / n; f = max(0.0, 1 - abs(u) ** 2.6) ** 0.62; w = 0.035 + 0.270 * f; h = 0.045 + 0.155 * f; cz = -0.68 + 0.05 * abs(u) ** 3; row = []
        for j in range(m):
            a = 2 * math.pi * j / m; c, s = math.cos(a), math.sin(a); q = noise.noise(Vector((u * 9, c * 1.6, s * 1.6))) * 0.016 + noise.noise(Vector((u * 38 + c, c * 2.5, s * 2.5))) * 0.007; tight = min(1, min(abs(u * L - x) for x in (-0.95, 0.75)) / 0.16) * min(1, f * 2)
            sag = -0.030 * max(0, -s) * (0.5 + 0.5 * math.sin(u * 21)) * f; row.append((u * L, (w + q * tight) * c, cz + (h + q * tight) * s + sag * tight))
        rings.append(row)
    M = "fabric-nylon-black" if (ROOT / "materials/fabric-nylon-black").exists() else "vinyl-black"; o = loft("cover", rings, M, seed=3, angle=80); smooth(o, 80)
    P, K, T = "paint-c97f8a", "plastic-black-matte", "steel-galvanized"; g = []
    for x in (-0.95, 0.75):
        u = x / L; f = (1 - abs(u) ** 2.6) ** 0.62; w, h = 0.035 + 0.270 * f + 0.004, 0.045 + 0.155 * f + 0.004; cz = -0.68 + 0.05 * abs(u) ** 3; loop = [(x, w * math.cos(a), cz + h * math.sin(a)) for a in [math.radians(t) for t in range(-215, 36, 10)]]; loop = [(x, -0.03, -0.29)] + loop + [(x, 0.03, -0.29)]
        s = ribbon("strap", loop, 0.045, 0.003, P, up=(1, 0, 0)); g.append(s); g += [rod("rope", [(x, 0, -0.30), (x, 0, -0.06)], 0.003, K, segments=6), rod("rope", [(x + 0.02, 0, -0.28), (x + 0.02, 0, -0.06)], 0.003, K, segments=6), box("bracket", (x - 0.05, -0.03, -0.012), (x + 0.07, 0.03, 0), T, 0.002, role="dynamic"), box("block", (x - 0.02, -0.014, -0.075), (x + 0.04, 0.014, -0.012), K, 0.004, role="dynamic"), box("block", (x - 0.025, -0.014, -0.315), (x + 0.045, 0.014, -0.265), K, 0.004, role="dynamic")]
    g += [rod("rope", [(-0.93, 0, -0.045), (0.77, 0, -0.045), (1.90, 0.0, -0.030)], 0.003, K, segments=6), box("bracket", (1.86, -0.03, -0.05), (1.94, 0.03, 0), T, 0.002, role="dynamic")]; fuse("hoist", g)
