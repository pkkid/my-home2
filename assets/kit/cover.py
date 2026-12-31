"""White covers for the pipes of a heat pump: a rounded channel that follows a path along a wall, with sleeves over its joints."""
import sys
from bl.common import *
from porchkit import *

WHITE = "enamel-white-outdoor"; HALF, DEEP = 0.0460, 0.0640


def section(half=HALF, deep=DEEP, n=9):
    """Open toward the wall: (across, distance from the wall)."""
    r = half; return [(-half, 0.0), (-half, deep - r)] + [(-r * math.cos(a), deep - r + r * math.sin(a)) for a in (math.pi * k / n for k in range(1, n))] + [(half, deep - r), (half, 0.0)]


def channel(name, path, grow=0.0, cap0=True, cap1=True, mat=WHITE):
    """path: points (x, z) on the wall. The channel bends with it."""
    P = [Vector(p) for p in path]; S = section(HALF + grow, DEEP + grow); bm = bmesh.new(); L = []
    for i, q in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); s = Vector((d.y, -d.x)); L.append([bm.verts.new((q.x + s.x * a, -b, q.y + s.y * a)) for a, b in S])
    for a, b in zip(L, L[1:]):
        for k in range(len(S) - 1): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    if cap0: bm.faces.new(L[0])
    if cap1: bm.faces.new(L[-1][::-1])
    o = finish(name, bm, mat, "shell", 40); world_uv(o); return o


def sleeve(a, b, grow=0.0024): return channel("sleeve", [a, b], grow)


def arc(center, r, a0, a1, n=8): return [(center[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), center[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def wall_cap(at, way):
    """End piece that turns the pipes into the wall: a rounded hood wider than the channel. way: direction it points to on the wall."""
    d = Vector(way).normalized(); o = []; rows = [(-0.030, 1.00, 1.0), (0.000, 1.0, 1.0), (0.030, 1.0, 0.99), (0.052, 0.97, 0.93), (0.070, 0.90, 0.80), (0.083, 0.78, 0.60), (0.090, 0.62, 0.36), (0.0925, 0.45, 0.10)]
    bm = bmesh.new(); L = []; s = Vector((d.y, -d.x))
    for t, k, g in rows: L.append([bm.verts.new((at[0] + d.x * t + s.x * a * k, -b * g, at[1] + d.y * t + s.y * a * k)) for a, b in section(HALF + 0.005, DEEP + 0.005)])
    for a, b in zip(L, L[1:]):
        for k in range(len(a) - 1): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bm.faces.new(L[0]); bm.faces.new(L[-1][::-1]); q = finish("cap", bm, WHITE, "shell", 60, hard=False); world_uv(q); return q


def boot(at, way, long=0.055):
    """Black flared collar where a cover meets a corner."""
    d = Vector(way); bm = bmesh.new(); L = []; s = Vector((d.y, -d.x))
    for t, g in ((0.0, 0.004), (0.010, 0.0045), (0.028, 0.009), (0.048, 0.020), (long, 0.0225)): L.append([bm.verts.new((at[0] + d.x * t + s.x * a, -b, at[1] + d.y * t + s.y * a)) for a, b in section(HALF + g, DEEP + g)])
    for a, b in zip(L, L[1:]):
        for k in range(len(a) - 1): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bm.faces.new(L[0]); bm.faces.new(L[-1][::-1]); q = finish("boot", bm, "rubber-black", "shell", 50); world_uv(q); return q
