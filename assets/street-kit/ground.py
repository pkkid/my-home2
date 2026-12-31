"""The land of the street: how high it is, how the road bends far away, and sheets that lie on it.

Everything is laid out on a straight plan first: x along the road, y as in the house. `bend` then moves the far ends, so that the road goes out of sight behind trees.
Between x -45 and 50 nothing moves, so the plan is the real position there."""
import json, math, pathlib, random
import bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from bl.common import add, material_spec

L = json.loads((pathlib.Path(__file__).parent / "land.json").read_text()); C, X0, Y0 = L["cell"], L["x0"], L["y0"]; SOUTH, WEST, EAST = (np.array(L[k]) for k in ("south", "west", "east"))
NEAR, FAR, MID = -16.6, -23.6, -20.1          # the edges and the middle of the road
V = Vector


def bend(x): return 0.0065 * max(0, x - 50) ** 2 - 0.0065 * max(0, -45 - x) ** 2


def land(x, y):
    """The height of the ground. It is the measured one in the yard, runs on at the sides, and rises a little toward the houses across the road."""
    if abs(x) >= 30 and y > -30: a = WEST if x < 0 else EAST; t = min(max((y - Y0) / C, 0), len(a) - 1.001); i = int(t); return float(a[i] + (a[i + 1] - a[i]) * (t - i))
    u, v = min(max((x - X0) / C, 0), SOUTH.shape[1] - 1.001), min(max((y - Y0) / C, 0), SOUTH.shape[0] - 1.001); i, j = int(u), int(v); u -= i; v -= j; p, q, r, s = SOUTH[j, i], SOUTH[j, i + 1], SOUTH[j + 1, i], SOUTH[j + 1, i + 1]
    z = float(p + u * (q - p) + v * (s - q) if u >= v else p + v * (r - p) + u * (s - r)); return z + 0.018 * min(max(-30 - y, 0), 40)


def road(x, y):
    """The top of the road: a crown in the middle, its edges just above the grass."""
    t = min(abs(y - MID) / 3.5, 1); return land(x, y) + 0.012 + 0.075 * (1 - t * t)


def at(x, y, z): return (x, y + bend(x), z)
def curve(P, step=0.25):
    P = [V(p) for p in P]; out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]; n = max(1, round((c - b).length / step))
        for i in range(n): t = i / n; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def ribbon(line, w):
    """An outline around a line. w: its width at every point, or one for all."""
    w = w if isinstance(w, list) else [w] * len(line); l, r = [], []
    for i, p in enumerate(line): d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized(); n = V((-d.y, d.x)); l.append(p + n * w[i] / 2); r.append(p - n * w[i] / 2)
    return r + l[::-1]


def within(P, p):
    hit = False
    for a, b in zip(P, P[1:] + P[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: hit = not hit
    return hit


def sheet(name, outline, z, mats, areas=(), spots=(), lines=(), skirt=None, smooth=40, role="dynamic"):
    """A sheet inside an outline, z(x, y) high. areas: [(outline, number of its material)], the last one wins. spots and lines: more points and edges to follow.
    skirt: (out, down), the soft edge around it, for the parts of the outline that `skirt[2]` says yes to."""
    pts, edges = [], []
    def loop(P): k = len(pts); pts.extend(V(p) for p in P); edges.extend((k + i, k + (i + 1) % len(P)) for i in range(len(P)))
    outline = [V(p) for p in outline]; loop(outline)
    for P, _ in areas: loop(P)
    for a, b in lines: k = len(pts); pts.extend((V(a), V(b))); edges.append((k, k + 1))
    pts += [V(p) for p in spots if within(outline, p)]; got, _, tris, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-5); v, f, mi = [at(p.x, p.y, z(p.x, p.y)) for p in got], [], []; uv = [tuple(p) for p in got]; boxes = [(min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)) for P, _ in areas]
    for t in tris:
        a, b, c = (got[i] for i in t); area = (b - a).cross(c - b); m = (a + b + c) / 3
        if abs(area) < 1e-8 or not within(outline, m): continue
        k = 0
        for (P, q), (l, r, d, u) in zip(areas, boxes):
            if l <= m.x <= r and d <= m.y <= u and within(P, m): k = q
        f.append(tuple(t) if area > 0 else tuple(t)[::-1]); mi.append(k)
    if skirt:
        out, down, ok = skirt; n = len(outline); turn = sum(a.cross(b) for a, b in zip(outline, outline[1:] + outline[:1])) > 0; rnd = random.Random(4); low = []
        for i, p in enumerate(outline): d = (outline[(i + 1) % n] - outline[i - 1]).normalized(); m = V((d.y, -d.x)) * (1 if turn else -1); q = p + m * out * rnd.uniform(0.7, 1.3); low.append((p, q))
        for i in range(n):
            (p, q), (r, s) = low[i], low[(i + 1) % n]
            if not (ok(p) and ok(r)): continue
            k = len(v); g = lambda w, dz: at(w.x, w.y, z(w.x, w.y) - dz); m0, m1 = p.lerp(q, 0.45), r.lerp(s, 0.45); v += [g(p, 0), g(r, 0), g(m1, down * 0.28), g(m0, down * 0.28), g(s, down), g(q, down)]; away = lambda w, o, dz: tuple(w + (w - o).normalized() * dz); uv += [tuple(p), tuple(r), away(m1, r, down * 0.28), away(m0, p, down * 0.28), away(s, r, down), away(q, p, down)]
            for t in ((0, 1, 2, 3), (3, 2, 4, 5)): f.append(tuple(k + j for j in (t[::-1] if turn else t))); mi.append(0)
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); size = [material_spec(m).get("size_m", [1, 1]) for m in mats]; me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for p, k in zip(f, mi) for i in p for c in (uv[i][0] / size[k][0], uv[i][1] / size[k][1])]); o = add(name, me, list(mats), role=role); me.polygons.foreach_set("material_index", mi); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.update(); return o
