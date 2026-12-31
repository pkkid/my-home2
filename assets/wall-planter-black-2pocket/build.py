"""A black wire ladder on the wall with two gray metal pockets, each with a small slate and a pothos. Height 0 is the lowest wire, the wall is 0.05 behind the origin."""
from bl.common import *
from potted import *


def build():
    W = 0.092; r = 0.0030; yb = 0.0440; m = "metal-black-powder"; H = 0.480; wires = [rod("frame", round_corners([(0, yb, 0.0), (W, yb, 0.0), (W, yb, H), (-W, yb, H), (-W, yb, 0.0), (-0.001, yb, 0.0)], 0.018, 5), r, m, 8)]
    for z in (0.165, 0.200, 0.300, 0.440): wires.append(rod("rung", [(-W, yb, z), (W, yb, z)], r * 0.85, m, 8))
    for z in (0.0, 0.300): wires.append(rod("cradle", round_corners([(-W * 0.86, yb, z + 0.004), (-W * 0.86, yb - 0.092, z + 0.004), (W * 0.86, yb - 0.092, z + 0.004), (W * 0.86, yb, z + 0.004)], 0.02, 5), r * 0.8, m, 8))
    for x in (-0.05, 0.05): wires.append(place(lathe("mount", [(0, 0.012), (0.006, 0.012), (0.008, 0.010), (0.008, 0.0)], m, segments=14), (x, 0.050, H - 0.002), (0, -1, 0)))
    fuse("frame", wires); P = []; M = "metal-zinc-gray"; B, S = Green(), Green()
    for k, z in enumerate((0.0085, 0.3085)):
        h = 0.108; back = yb - 0.0035; ring = lambda a, d, t: (a * math.cos(t), back - d * math.sin(t))      # half an oval, open at the top
        side = lambda q, inn=0.0: [ring(0.070 + 0.014 * q - inn, 0.066 + 0.014 * q - inn, math.pi * i / 20) for i in range(21)]
        rows = [[(x, y, z + h * q) for x, y in side(q)] for q in (0.0, 0.02, 0.25, 0.5, 0.75, 0.96, 1.0)]; P.append(shell("pocket", rows, M, 0.0012, angle=40)); b = back - 0.0008
        P.append(rod("bead", [(x, y, z + h) for x, y in side(1.0)], 0.0022, M, 8)); P.append(slab("back", [(-0.072, back - 0.0010), (0.072, back - 0.0010), (0.072, back + 0.0008), (-0.072, back + 0.0008)], z, z + h, M, edge=0.0003)); P.append(slab("floor", side(0.0), z, z + 0.0012, M, edge=0.0002))
        t = [math.pi * (0.5 + 0.36 * (i / 8 - 0.5)) for i in range(9)]; P.append(shell("slate", [[(ring(0.0700 + 0.014 * q + 0.0022, 0.066 + 0.014 * q + 0.0022, a) + (z + h * q,)) for a in t] for q in (0.24, 0.5, 0.80)], "chalkboard-black", 0.0014, angle=40))
        s = soil(z + h - 0.020, 0.076, 12 + k); s.data.transform(Matrix.Translation((0, back - 0.038, 0)) @ Matrix.Diagonal((0.98, 0.46, 1, 1))); s.data.transform(Matrix.Translation((0, 0, 0)))
        g = Vector((0, back - 0.036, 0)); keep = len(B.V), len(S.V); pothos(B, S, z + h - 0.018, 0.045, 11 if k else 9, 0.135 if k else 0.095, 0.074, 90 + k, spread=0.085, low=0.25)
        for G, i0 in ((B, keep[0]), (S, keep[1])): G.V[i0:] = [Vector((v.x * 1.1, -abs(v.y + 0.028) * 0.62 + 0.026, v.z)) + g for v in G.V[i0:]]
        out = lambda q: Vector((0.15 * (1 if q.x > 0 else -1), -1, 0.15))
        if k: vine(B, S, [(0.03, 0.0, z + h - 0.01), (0.07, -0.025, z + h + 0.045), (0.115, -0.035, z + h + 0.020), (0.150, -0.030, z + h - 0.02), (0.175, -0.028, z + h - 0.075)], 0.072, 101, every=0.05, face=out); vine(B, S, [(-0.03, 0.0, z + h - 0.01), (-0.07, -0.03, z + h + 0.04), (-0.115, -0.035, z + h - 0.02), (-0.125, -0.030, z + h - 0.13), (-0.118, -0.032, z + h - 0.24)], 0.070, 102, every=0.055, face=out)
        else: vine(B, S, [(0.03, -0.01, z + h - 0.01), (0.075, -0.035, z + h + 0.035), (0.110, -0.040, z + h - 0.02), (0.112, -0.036, z + h - 0.10), (0.120, -0.034, z + h - 0.17)], 0.066, 103, every=0.05, face=out)
    fuse("pockets", P); B.done("leaves", "leaf-pothos-green"); S.done("vines", "stem-green")
