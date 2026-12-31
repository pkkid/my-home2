"""Small white base cabinet with one drawer over one door and a butcher block top. The door and drawer stay closed."""
from shapes import *


def build():
    P = "paint-trim-white"; W, F, B, H = 0.225, -0.270, 0.280, 0.875; p = [box("case", (-W, F + 0.020, 0.095), (W, B, H), P, 0.0015), box("kick", (-W + 0.002, F + 0.075, 0), (W - 0.002, B, 0.096), P, 0)]
    def door(z0, z1, r=0.052):
        a = W - 0.012; q = [box("s", (s * a, F, z0), (s * (a - r), F + 0.020, z1), P, 0.002) for s in (-1, 1)] + [box("r", (-a + r, F, z), (a - r, F + 0.020, z + r), P, 0.002) for z in (z0, z1 - r)] + [box("m", (-a + r, F + 0.009, z0 + r), (a - r, F + 0.020, z1 - r), P, 0)]; return q
    p += door(0.110, 0.685) + [box("drawer", (-W + 0.012, F, 0.695), (W - 0.012, F + 0.020, H - 0.012), P, 0.003)]
    for o in p: world_uv(o)
    pull = lambda A: rod("pull", bend(A, 4), 0.0048, "metal-bronze-dark", 10); y = F - 0.028; p += [pull([(-0.055, F, 0.780), (-0.050, y, 0.780), (0.050, y, 0.780), (0.055, F, 0.780)]), pull([(0.150, F, 0.545), (0.150, y, 0.550), (0.150, y, 0.645), (0.150, F, 0.650)])]
    for o in p: o["role"] = "shell"
    p.append(board("top", (-0.235, F - 0.018, H), (0.235, B, H + 0.038), "bamboo-butcher-block", "x", 0.004, 3)); fuse("cabinet", p)
