"""White PVC pipes of the pool equipment: from the pump over the filter and the heater, and back into the ground. Origin on the pad in the middle between filter and heater, which stand 1.3 m apart along X."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "plastic-pvc-white"


def build():
    P = []; r = 0.0302
    def pipe(points):
        q = [V(p) for p in points]; P.append(rod("pipe", corner_path(q, 0.045, 4), r, M, 14))
        for i in range(1, len(q) - 1):
            for d in ((q[i - 1] - q[i]).normalized(), (q[i + 1] - q[i]).normalized()): P.append(rod("socket", [q[i] + d * 0.040, q[i] + d * 0.085], 0.036, M, 14))
    z = 0.82; pipe([(-0.65 + 0.15, 0.05, z), (-0.36, 0.05, z), (-0.36, 0.05, 0.22), (0.24, 0.05, 0.22)]); pipe([(-0.65, -0.16, z), (-0.65, -0.34, z), (-0.65, -0.34, 0.14), (-0.30, -0.34, 0.14)]); pipe([(0.26, -0.10, 0.32), (0.10, -0.10, 0.32), (0.10, -0.10, -0.12)]); pipe([(-0.95, 0.0, -0.12), (-0.95, 0.0, 0.34), (-0.95, -0.34, 0.34), (-0.95, -0.34, 0.24)])
    B = "plastic-black-satin"; P += [rod("pump", [(-0.30, -0.34, 0.14), (0.02, -0.34, 0.14)], 0.075, B, 24), rod("motor", [(0.02, -0.34, 0.14), (0.24, -0.34, 0.14)], 0.068, "metal-paint-gray", 24), place(turned("strainer", [(0, 0), (0.085, 0), (0.088, 0.01), (0.088, 0.17), (0.098, 0.175), (0.098, 0.20), (0.05, 0.215), (0, 0.215)], B, 28), (-0.36, -0.34, 0.0)), box("feet", (-0.20, -0.42, 0), (0.18, -0.26, 0.07), B, 0.004)]
    for x, y, h in ((-0.36, 0.05, 0.55), (0.10, -0.10, 0.12)): P.append(rod("valve", [(x, y, h - 0.05), (x, y, h + 0.05)], 0.042, M, 16)); P.append(bar("lever", [(x - 0.05, y - 0.055, h), (x + 0.05, y - 0.055, h)], 0.022, 0.012, "plastic-red-gloss", across=(0, 0, 1), r=0.004)); P.append(rod("stem", [(x, y - 0.03, h), (x, y - 0.055, h)], 0.010, M, 8))
    o = fuse("pipes", P); o["role"] = "dynamic"; b = [v.co for v in o.data.vertices]; print("SIZE", [round(max(p[i] for p in b) - min(p[i] for p in b), 3) for i in range(3)])
