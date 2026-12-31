"""Low round patio table of black cast metal: a rim, a top of crossed bars, and four curled legs."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "iron-black-satin"


def build():
    R = 0.52; z = 0.45; P = [turned("rim", [(R - 0.045, z - 0.010), (R - 0.040, z), (R - 0.006, z), (R, z - 0.006), (R, z - 0.030), (R - 0.008, z - 0.034), (R - 0.012, z - 0.012), (R - 0.045, z - 0.010)], M, 64), turned("hub", [(0, z - 0.001), (0.075, z - 0.001), (0.085, z - 0.004), (0.085, z - 0.016), (0, z - 0.016)], M, 32)]
    for a in (0, 90):
        for c in np.arange(-0.44, 0.45, 0.08):
            h = math.sqrt((R - 0.03) ** 2 - c * c); q = math.radians(a + 45); o = flat_bar("lattice", [(-h, c, z - 0.006 - a / 30000), (h, c, z - 0.006 - a / 30000)], 0.020, 0.005, M, (0, 1, 0)); place(o, spin=q); P.append(o)
    for k in range(4):
        q = math.radians(45 + 90 * k); L = bend([(R - 0.05, z - 0.03), (R - 0.02, 0.34), (R - 0.14, 0.20), (R - 0.12, 0.08), (R - 0.05, 0.014)], 4); P.append(rod("leg", [(p[0] * math.cos(q), p[0] * math.sin(q), p[1]) for p in L], 0.0125, M, 8)); P.append(rod("curl", [(p[0] * math.cos(q), p[0] * math.sin(q), p[1]) for p in scroll(R - 0.165, 0.33, 0.070, 0.016, -20, 420, 20)], 0.0065, M, 6))
        P.append(place(turned("foot", [(0, 0), (0.017, 0), (0.019, 0.006), (0.013, 0.018), (0, 0.02)], M, 12), ((R - 0.05) * math.cos(q), (R - 0.05) * math.sin(q), 0)))
    P.append(rod("ring", [(0.385 * math.cos(a), 0.385 * math.sin(a), 0.205) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.008, M, 6, closed=True)); o = fuse("table", P); o["role"] = "dynamic"; middle([o])
