"""Ergonomic desk chair: a tall back of open woven links between two uprights, a crowned top rail, a lumbar pad on a cross bar with an oval knob,
arms with soft pads, and a five-star base. The weave is real: horizontal strands with slanted links between them."""
from chairkit import *

Z0, Z1 = 0.515, 1.005


def half(v): return 0.172 + 0.054 * max(0, v) ** 0.9


def S(u, v):
    z = Z0 + (Z1 - Z0) * v; y = 0.156 + 0.118 * max(0, v - 0.18) ** 1.25 / 0.82 ** 1.25 + 0.55 * max(0, 0.18 - v) ** 2; z += 0.020 * (1 - u * u) * max(0, v) ** 6; return u * half(v), y - 0.046 * u * u * (1 - 0.25 * v) + 0.004, z


def build():
    p = star(R=0.300); rows, cols = 33, 22
    # ---- the weave
    row, link_a, link_b = [], [], []
    for r in range(rows + 1):
        v = r / rows; o = 0.5 * (r % 2); row.append(((-1.03, v), (1.03, v)))
        if r == rows: break
        for c in range(-1, cols + 1):
            u0 = (c + o) / cols * 2 - 1
            for d, out in ((1, link_a), (-1, link_b)):
                u1 = u0 + d / cols
                if -1.03 <= u0 <= 1.03 and -1.05 <= u1 <= 1.05: out.append(((u0, v), (u1, (r + 1) / rows)))
    thick = lambda u, v: 0.0060 - 0.0016 * v; thin = lambda u, v: 0.0056 - 0.0021 * v
    back = [strands("row", S, row, thick, -0.0012, BLACK, 26, wave=lambda k, t: 0.0011 * (1 if (t + k) % 2 else -1)), strands("link", S, link_a, thin, 0.0, BLACK, 1), strands("link", S, link_b, thin, 0.0011, BLACK, 1)]; p += back
    # ---- uprights, top rail
    for s in (-1, 1):
        path, W, T = [], [], []
        for i in range(17):
            v = -0.27 + 1.29 * i / 16; x, y, z = S(1, max(v, 0)); z = Z0 + (Z1 - Z0) * v; k = max(0, -v); path.append((s * (x + 0.013 - 0.030 * k), y + 0.010 - 0.02 * k, z)); W.append(0.034 + 0.010 * math.exp(-((v - 0.05) / 0.35) ** 2) - 0.022 * max(0, k - 0.12) / 0.15); T.append(0.026 + 0.012 * math.exp(-((v - 0.05) / 0.3) ** 2) - 0.012 * max(0, k - 0.12) / 0.15)
        p.append(bar("upright", path, W, T, BLACK, across=(1, 0.18 * s, 0), r=0.010, corner=4, ease=0.004, hard=False, angle=60)); a, b = Vector(path[-1]), Vector((s * 0.2445, 0, 0))
        p.append(place(turned("cap", [(0, 0.024), (0.011, 0.0235), (0.0165, 0.019), (0.0172, 0.012), (0.0172, -0.030)], BLACK, segments=20), (a.x + s * 0.004, a.y, 0.988), (s, -0.25, 0)))
    rail = []
    for i in range(29): u = -1.10 + 2.20 * i / 28; x, y, z = S(u, 1); rail.append((x, y + 0.004, Z1 + 0.008 + 0.021 * (1 - (u / 1.1) ** 2)))
    p.append(bar("rail", rail, [0.022 + 0.020 * (1 - abs(-1.1 + 2.2 * i / 28) / 1.1) ** 0.5 for i in range(29)], 0.019, SATIN, across=(0, 0.12, 1), r=0.008, corner=3, ease=0.004, hard=False, angle=60))
    low = [S(-1.05 + 2.1 * i / 20, -0.004) for i in range(21)]; p.append(bar("lower", low, 0.016, 0.012, BLACK, across=(0, 0, 1), r=0.005, corner=2, ease=0.002, hard=False, angle=60))
    # ---- lumbar support behind the weave
    rows_ = []
    for i in range(9):
        t = i / 8; rows_.append([])
        for j in range(25): u = -1 + 2 * j / 24; q = 0.86 * (1 - 0.05 * (2 * t - 1) ** 4); x, y, z = S(u * q * 0.80, 0.07 + 0.15 * t); edge = 0.010 * (abs(u) ** 6); rows_[-1].append((x, y + 0.012 + edge * 0.3, z + 0.010 * u * u * (t - 0.4) * 2))
    p.append(shell("pad", rows_, SATIN, thick=-0.0045, angle=60))
    for dz, bow, w in ((0.0, 0.016, 0.016), (-0.026, 0.026, 0.013)):
        path = []
        for i in range(25): u = -1 + 2 * i / 24; x, y, z = S(u, 0.075); path.append((x * 1.03, y + 0.024 + 0.010 * (1 - u * u), 0.548 + dz + 0.022 - bow * (1 - u * u) - 0.006 * math.exp(-(u / 0.2) ** 2)))
        p.append(bar("cross", path, w, 0.012, SATIN, across=(0, 0, 1), r=0.005, corner=3, ease=0.003, hard=False, angle=60))
    k = turned("knob", [(0, 0.016), (0.012, 0.0165), (0.026, 0.0172), (0.0335, 0.0162), (0.0370, 0.0125), (0.0375, 0.006), (0.0345, 0), (0.020, -0.012)], SATIN, segments=32); k.data.transform(Matrix.Diagonal((1.28, 0.86, 1, 1))); place(k, (0, 0.206, 0.540), (0, 1, 0.04)); p.append(k); smooth(k, 45)
    # ---- the frame that carries the back, from the uprights to under the seat
    yoke = []
    for i in range(9):
        t = i / 8; z = 0.485 - 0.100 * t; yoke.append([])
        for j in range(21): u = -1 + 2 * j / 20; x = u * (0.196 - 0.050 * t); yoke[-1].append((x, 0.185 - 0.050 * u * u - 0.075 * t ** 1.7 + 0.006 * math.sin(math.pi * t), z + 0.028 * (1 - u * u) * (0.35 - t) * 0.9))
    p.append(shell("yoke", yoke, BLACK, thick=-0.007, angle=60)); p.append(box("mechanism", (-0.085, -0.120, 0.352), (0.085, 0.120, 0.398), BLACK, bevel=0.012))
    # ---- seat
    out = rounded([(-0.225, -0.262), (0.225, -0.262), (0.245, 0.02), (0.205, 0.182), (-0.205, 0.182), (-0.245, 0.02)], [0.09, 0.09, 0.10, 0.08, 0.08, 0.10], 6); fine = []
    for a, b in zip(out, out[1:] + out[:1]): n = max(1, round(math.dist(a, b) / 0.03)); fine += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    c = cushion("seat", fine, 0.412, 0.476, "fabric-mesh-black", edge=0.024, crown=0.010, bulge=0.004, rings=6, seed=3); pan = slab("pan", [(x * 0.975, y * 0.975) for x, y in fine], 0.392, 0.414, BLACK, edge=0.008, seed=1, steps=3, angle=60)
    for o in (c, pan):
        for v in o.data.vertices: f = max(0, -v.co.y - 0.14) / 0.12; v.co.z -= 0.026 * f * f - 0.008 * (v.co.x / 0.22) ** 2 * (v.co.z > 0.45)
        o.data.update(); p.append(o)
    # ---- arms
    for s in (-1, 1):
        o = [(s * x, y) for x, y in rounded([(0.243, -0.165), (0.318, -0.150), (0.323, 0.050), (0.250, 0.075)], [0.030, 0.034, 0.034, 0.030], 6)]; pad = slab("arm-pad", o, 0.650, 0.676, "rubber-black", edge=0.010, seed=1, steps=4, angle=70); smooth(pad, 70); p.append(pad)
        p.append(bar("arm-post", [(s * 0.283, 0.004, 0.655), (s * 0.284, 0.002, 0.60), (s * 0.285, 0.000, 0.50), (s * 0.284, -0.002, 0.43), (s * 0.270, -0.002, 0.392), (s * 0.235, 0, 0.378), (s * 0.075, 0, 0.375)], [0.050, 0.044, 0.044, 0.046, 0.050, 0.052, 0.055], [0.026, 0.022, 0.024, 0.024, 0.022, 0.018, 0.016], BLACK, across=(0, 1, 0), r=0.008, corner=3, hard=False, angle=60))
        p.append(rod("lever", [(s * 0.08, -0.07 * s, 0.372), (s * 0.20, -0.07 * s, 0.372), (s * 0.255, -0.075 * s, 0.368)], 0.0055, SATIN, segments=8)); p.append(slab("paddle", [(s * (0.262 + 0.030 * math.cos(a)), -0.077 * s + 0.013 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))], 0.364, 0.372, SATIN, edge=0.002, seed=1))
    fuse("chair", p)
    o = bpy.data.objects["chair"]; o["role"] = "shell"; o.data.transform(Matrix.Translation((0, -0.022, 0)))
