"""Narrow sideboard in very dark cherry, built like a mantel: a deep stepped cornice, a plain frieze, flat pillars with small caps, two paneled doors between them, and a stepped plinth."""
from shapes import *

M = "dining-cherry-dark"


def step(name, hw, y1, prof, seed):
    """A molding around the front and both sides. prof: (how far out, height), from bottom to top."""
    o = loft(name, [[(sx * (hw + u), (-1 if sy < 0 else 0) * (y1 + u) + (0.17 if sy > 0 else 0), z) for sx, sy in ((-1, 1), (-1, -1), (1, -1), (1, 1))] for u, z in prof], M, seed=seed); return grain(o, "x", seed)


def build():
    B, Y, H = 0.170, 0.130, 0.960; p = [board("case", (-0.490, -Y + 0.022, 0.07), (0.490, B, 0.84), M, "x", 0.002, 1), board("frieze", (-0.495, -Y, 0.700), (0.495, B, 0.842), M, "x", 0.0025, 2)]
    p.append(step("cornice", 0.495, Y, [(0, 0.838), (0.006, 0.840), (0.008, 0.850), (0.014, 0.853), (0.017, 0.866), (0.026, 0.880), (0.040, 0.892), (0.043, 0.902), (0.050, 0.905), (0.052, 0.920)], 3)); p.append(board("top", (-0.560, -Y - 0.062, 0.920), (0.560, B, H), M, "x", 0.007, 4))
    p.append(step("plinth", 0.495, Y, [(0.018, 0), (0.018, 0.075), (0.012, 0.084), (0.004, 0.088), (0, 0.094)], 5))
    for s in (-1, 1):
        x0, x1 = s * 0.495, s * 0.375; p.append(board("pillar", (x0, -Y, 0.08), (x1, -Y + 0.03, 0.702), M, "z", 0.0025, 7 + s)); p.append(board("cap", (x0 + s * 0.006, -Y - 0.010, 0.672), (x1 - s * 0.006, -Y + 0.01, 0.700), M, "x", 0.004, 11 + s)); p.append(board("inset", (x0 - s * 0.028, -Y - 0.004, 0.150), (x1 + s * 0.028, -Y + 0.01, 0.630), M, "z", 0.003, 15 + s))
        a, b = s * 0.0015, s * 0.3735; y = -Y + 0.012; z0, z1 = 0.098, 0.697; f = 0.058; p += [board("stile", (a, y, z0), (a + s * f, y + 0.02, z1), M, "z", 0.002, 21 + s), board("stile", (b - s * f, y, z0), (b, y + 0.02, z1), M, "z", 0.002, 25 + s), board("rail", (a + s * f, y, z0), (b - s * f, y + 0.02, z0 + f), M, "x", 0.002, 29 + s), board("rail", (a + s * f, y, z1 - f), (b - s * f, y + 0.02, z1), M, "x", 0.002, 33 + s)]
        ins = lambda i, d: [(q, y + d, z) for q, z in ((a + s * (f + i), z0 + f + i), (b - s * (f + i), z0 + f + i), (b - s * (f + i), z1 - f - i), (a + s * (f + i), z1 - f - i))]; q = loft("panel", [ins(-0.004, 0.012), ins(0.004, 0.010), ins(0.030, 0.0035), ins(0.033, 0.0015)], M, seed=41 + s); p.append(grain(q, "z", 41 + s))
        p.append(place(turned("knob", [(0, 0), (0.006, 0), (0.0055, 0.010), (0.012, 0.016), (0.0145, 0.022), (0.011, 0.027), (0, 0.0285)], "metal-bronze-dark", 24), (s * 0.030, y, 0.44), (0, -1, 0)))
    fuse("sideboard", p)
