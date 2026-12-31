"""Pool lounger: a black tube frame with a taut dark mesh, its back raised halfway."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "metal-black-powder"


def build():
    w = 0.31; z = 0.36; turn = 0.28; a = math.radians(38); end = (turn + 0.74 * math.cos(a), z + 0.74 * math.sin(a)); P = []; side = [(-0.98, z), (turn, z)]
    for s in (-1, 1):
        x = s * w; P += [rod("rail", [(x, -0.98, z), (x, turn, z), (x, 0.90, z)], 0.0145, M, 10), rod("back", [(x * 0.97, turn, z + 0.012), (x * 0.97, *end)], 0.0135, M, 10)]
        for y, l in ((-0.72, -0.06), (0.72, 0.06)): P += [rod("leg", [(x, y, z), (x * 1.02, y + l, 0.012)], 0.0135, M, 10), place(turned("cap", [(0, 0), (0.0185, 0), (0.0185, 0.03), (0.0140, 0.032)], "plastic-black-matte", 12), (x * 1.02, y + l, 0))]
        P.append(rod("prop", [(x * 0.90, turn + 0.46 * math.cos(a), z + 0.46 * math.sin(a)), (x * 0.90, turn + 0.55, z)], 0.0075, M, 8))
    for y in (-0.98, 0.90): P.append(rod("end", [(-w, y, z), (w, y, z)], 0.0145, M, 10))
    P.append(rod("top", [(-w * 0.97, *end), (w * 0.97, *end)], 0.0135, M, 10)); P.append(rod("foot-bar", [(-w * 1.02, -0.76, 0.12), (w * 1.02, -0.76, 0.12)], 0.009, M, 8)); P.append(rod("foot-bar", [(-w * 1.02, 0.765, 0.12), (w * 1.02, 0.765, 0.12)], 0.009, M, 8))
    line = [(-0.965, z + 0.014), (-0.94, z + 0.012), (-0.45, z - 0.002), (0.05, z), (turn - 0.04, z + 0.012), (turn + 0.05, z + 0.055), (turn + 0.36 * math.cos(a), z + 0.36 * math.sin(a) - 0.002), (end[0] - 0.012, end[1] - 0.002)]
    P.append(sheet("sling", [[(x, y, h - 0.010 * (1 - (x / 0.295) ** 2)) for x in np.linspace(-0.295, 0.295, 9)] for y, h in [tuple(p) for p in bend(line, 3)]], "fabric-mesh-black", 0.003))
    o = fuse("lounger", P); o["role"] = "dynamic"; middle([o])
