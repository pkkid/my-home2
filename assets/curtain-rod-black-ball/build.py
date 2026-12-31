"""Black curtain rod with clear glass balls, on three brackets. The rod's middle is 0.025 above the origin; the wall is 0.099 behind it (+Y)."""
from kidkit import *


def build():
    k = "metal-black-powder"; L, z, w = 0.872, 0.025, 0.099; parts = [rod("rod", [(-L, 0, z), (0.10, 0, z)], 0.0125, k, 20), rod("rod", [(0.10, 0, z), (L, 0, z)], 0.0108, k, 20)]
    for s in (-1, 1):
        c = turned("collar", [(0, -0.004), (0.0150, -0.004), (0.0165, 0.000), (0.0165, 0.006), (0.0130, 0.0085), (0.0095, 0.0120), (0.0110, 0.0145), (0.0125, 0.0160), (0, 0.0165)], k, 24); place(c, (s * (L - 0.008), 0, z), (s, 0, 0)); parts.append(c); b = lathe("ball", [(0.0235 * math.sin(a), -0.0235 * math.cos(a)) for a in np.linspace(0.42, math.pi, 15)[:-1]] + [(0, 0.0235)], "glass-clear", segments=32, role="glass"); smooth(b, 180); place(b, (s * (L + 0.0245), 0, z), (s, 0, 0)); core = turned("pin", [(0, 0), (0.0045, 0), (0.0045, 0.006), (0, 0.007)], "metal-nickel", 12); place(core, (s * (L + 0.007), 0, z), (s, 0, 0)); parts.append(core)
    for x in (-0.830, 0.0, 0.830):
        parts.append(prism("plate", [(0, 0.0125, 0.0300), (0.002, 0.0135, 0.0310), (0.0045, 0.0135, 0.0310), (0.0055, 0.0125, 0.0300)], k, 0.004, wall=True, center=(x, z - 0.006))); parts[-1].data.transform(Matrix.Translation((0, w, 0))); parts.append(rod("post", [(x, w - 0.004, z - 0.0195), (x, 0.004, z - 0.0195)], 0.0055, k, 12)); parts.append(bar("cradle", [(x, -0.0160 * math.sin(a), z - 0.0160 * math.cos(a)) for a in np.linspace(-1.75, 1.75, 11)], 0.014, 0.0030, k, across=(1, 0, 0), r=0.0008, corner=1, ease=0.0004)); parts += screw((x, w - 0.0056, z + 0.014), (0, -1, 0), 0.0036, k); parts.append(rod("lock", [(x, -0.0155, z), (x, -0.0215, z)], 0.0036, k, 8))
    fuse("rod", parts)
