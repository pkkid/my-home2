"""Pool heat pump: a round black housing with slots all around and a fan under a grille on top."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "plastic-black-satin"


def build():
    R, H = 0.38, 0.88; P = [turned("base", [(0, 0), (R + 0.02, 0), (R + 0.025, 0.008), (R + 0.025, 0.060), (R + 0.004, 0.075), (R - 0.03, 0.078), (0, 0.078)], M, 56), turned("core", [(R - 0.035, 0.07), (R - 0.035, H - 0.16)], "coil-fins-aluminum", 48)]
    P[1].data.materials[0] = material("plastic-black-dull")
    for k in range(17): z = 0.105 + k * 0.036; P.append(turned("louver", [(R - 0.030, z + 0.012), (R - 0.002, z - 0.006), (R, z - 0.002), (R - 0.028, z + 0.017), (R - 0.030, z + 0.012)], M, 48))
    for k in range(6): a = math.radians(60 * k + 10); P.append(flat_bar("rib", [(R * math.cos(a), R * math.sin(a), 0.07), (R * math.cos(a), R * math.sin(a), H - 0.15)], 0.045, 0.012, M, (-math.sin(a), math.cos(a), 0)))
    P.append(turned("top", [(R - 0.03, H - 0.165), (R + 0.012, H - 0.165), (R + 0.022, H - 0.150), (R + 0.020, H - 0.10), (R - 0.02, H - 0.03), (R - 0.09, H - 0.012), (R - 0.100, H - 0.02), (R - 0.100, H - 0.09)], M, 56)); P.append(turned("dark", [(R - 0.10, H - 0.088), (0, H - 0.088)], "backing-black", 40))
    for r in (0.05, 0.10, 0.15, 0.20, 0.25): P.append(rod("ring", [(r * math.cos(a), r * math.sin(a), H - 0.012 - r * 0.02) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.0035, M, 5, closed=True))
    for k in range(6): a = math.pi * k / 3; P.append(rod("spoke", [(0, 0, H - 0.012), (0.29 * math.cos(a), 0.29 * math.sin(a), H - 0.018)], 0.004, M, 5))
    for k in range(3): a = 2 * math.pi * k / 3; P.append(loft("blade", [[(r * math.cos(a + e) , r * math.sin(a + e), H - 0.055 + g) for e, g in ((-0.35, 0.014), (0.35, -0.018), (0.35, -0.021), (-0.35, 0.011))] for r in (0.05, 0.16, 0.265)], "plastic-graphite"))
    P.append(box("panel", (-0.14, -R - 0.022, 0.42), (0.14, -R + 0.05, 0.70), M, 0.012)); P.append(box("cover", (-0.075, -R - 0.0245, 0.56), (0.075, -R - 0.020, 0.66), "plastic-smoke-dark", 0.003)); o = fuse("heater", P); o["role"] = "dynamic"; middle([o])
