"""Helpers for what stands around the pool: piles of stone, molded panels, and flat bars of cast metal."""
import math, random
from bl.common import *
from shapes import *

V = Vector


def middle(objs, floor=True):
    """Moves all parts together so that their middle stands on the origin."""
    P = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]; lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]; d = V((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] if floor else 0))
    for o in objs: o.data.transform(Matrix.Translation(d)); o.data.update()
    print("SIZE", [round(hi[i] - lo[i], 3) for i in range(3)]); return d


def boulder(name, at, size, seed, detail=3, mat="stone-boulder-brown", rough=0.24, sunk=0.12, spin=0.0):
    """A field boulder that sits a little in the ground: flat underneath, so that nothing hangs in the air."""
    o = stone(name, (0, 0, 0), size, mat, seed, detail, rough, "dynamic", 0.0); low = -size[2] / 2 * (1 - 2 * sunk)
    for v in o.data.vertices: v.co.z = max(v.co.z, low) - low
    o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(spin, 4, "Z")); o.data.update(); smooth(o, 70); return o


def flat_bar(name, points, w, t, mat, across, r=0.0015): return bar(name, points, w, t, mat, across=across, r=r, corner=1, ease=0)


def scroll(cx, cz, r0, r1, a0, a1, n=14):
    """Points of a curl in x and z, from radius r0 to r1 between two angles in degrees."""
    return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + (r0 + (r1 - r0) * i / n) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def grooved(name, w, h, t, mat, pitch=0.1, deep=0.004, gap=0.010, role="shell"):
    """An upright molded panel with vertical grooves on its front (-Y), standing on z=0, its back at y=0."""
    n = max(1, round(w / pitch)); p = w / n; line = [(-w / 2, -t)]
    for i in range(1, n): x = -w / 2 + i * p; line += [(x - gap, -t), (x - gap * 0.4, -t + deep), (x + gap * 0.4, -t + deep), (x + gap, -t)]
    line += [(w / 2, -t), (w / 2, 0), (-w / 2, 0)]; return extrude(name, line, h, mat, axis="z", at=0, role=role)


def gate(clear):
    """A gate leaf for an opening of `clear` between the middles of two posts. The hinge is at x=0, the leaf reaches along +X, the ground is z=0."""
    M, H, x0, x1 = "metal-black-powder", 1.22, 0.062, clear - 0.055; P = []
    for x in (x0 + 0.019, x1 - 0.019): P.append(box("stile", (x - 0.019, -0.019, 0.07), (x + 0.019, 0.019, H), M, 0.002))
    for z, h in ((0.10, 0.032), (H - 0.200, 0.030), (H - 0.034, 0.034)): P.append(box("rail", (x0 + 0.036, -0.014, z), (x1 - 0.036, 0.014, z + h), M, 0.0015))
    n = round((x1 - x0 - 0.05) / 0.112)
    for i in range(1, n): x = x0 + 0.025 + (x1 - x0 - 0.05) * i / n; P.append(box("picket", (x - 0.008, -0.008, 0.12), (x + 0.008, 0.008, H - 0.02), M, 0.001))
    for z in (0.26, 0.96): P += [box("strap", (0.0, -0.022, z), (x0 + 0.045, -0.016, z + 0.06), M, 0.001), place(turned("pin", [(0, 0), (0.0085, 0), (0.0085, 0.085), (0, 0.085)], M, 12), (0, -0.019, z - 0.012))]
    P += [box("latch", (x1 - 0.05, -0.045, 0.94), (x1 + 0.012, -0.018, 1.10), "plastic-black-satin", 0.006), place(turned("knob", [(0, 0), (0.013, 0), (0.015, 0.012), (0.012, 0.024), (0, 0.026)], "plastic-black-satin", 16), (x1 - 0.02, -0.032, 1.10))]
    o = fuse("leaf", P); o["role"] = "dynamic"; print("SIZE", [round(v, 3) for v in o.dimensions]); return o
