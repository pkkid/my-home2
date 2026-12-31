"""Rocks piled up behind the deep end: big ones below, flat ones that step down toward the water, and a dark basin between them. The water is turned off."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *



def build():
    r = random.Random(4); P = []
    def put(x, y, z, w, d, h, big=False, spin=None): P.append(boulder("rock", (x, y, z), (w, d, h), len(P) + 11, 4 if big else 2, rough=0.34, spin=r.uniform(-0.5, 0.5) if spin is None else spin))
    for x, y, w, d, h in ((-1.30, 0.05, 0.72, 0.62, 0.42), (-0.72, 0.22, 0.80, 0.66, 0.58), (0.02, 0.34, 0.90, 0.60, 0.62), (0.78, 0.20, 0.78, 0.68, 0.52), (1.32, 0.02, 0.66, 0.60, 0.38)): put(x, y, 0, w, d, h, True)       # back row
    for x, y, w, d, h in ((-1.02, -0.36, 0.52, 0.40, 0.30), (-0.52, -0.38, 0.58, 0.42, 0.26), (0.02, -0.40, 0.66, 0.44, 0.20), (0.55, -0.38, 0.54, 0.40, 0.27), (1.02, -0.34, 0.48, 0.40, 0.29)): put(x, y, 0, w, d, h, True)    # front row
    for x, y, z, w, d, h in ((-0.42, 0.20, 0.46, 0.62, 0.46, 0.24), (0.42, 0.24, 0.48, 0.60, 0.48, 0.25), (0.0, 0.30, 0.58, 0.72, 0.44, 0.17), (0.02, -0.02, 0.30, 0.62, 0.50, 0.13), (0.0, -0.26, 0.15, 0.56, 0.40, 0.11)): put(x, y, z, w, d, h, True, 0.1)   # ledges
    for x, y, w, d, h in ((-0.95, -0.08, 0.9, 0.6, 0.40), (-0.3, 0.0, 0.95, 0.75, 0.52), (0.4, 0.0, 0.95, 0.72, 0.50), (1.0, -0.08, 0.8, 0.6, 0.36)): put(x, y, 0, w, d, h, True)      # the core, so that no light shows between the others
    for k in range(20): a = r.uniform(0, math.pi * 2); s = r.uniform(0.10, 0.21); put(1.42 * math.cos(a), 0.56 * math.sin(a) - 0.02, 0, s, s * 0.8, s * 0.62)
    for k in range(8): put(r.uniform(-0.9, 0.9), r.uniform(-0.16, -0.05), 0.10, 0.2, 0.17, 0.15)
    o = fuse("rocks", P); o["role"] = "dynamic"; middle([o])
