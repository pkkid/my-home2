"""Shapes on the ground: the measured yard, outlines that are softened, clipped, and moved in and out, and flat stones with cut edges."""
import json, math, random
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
from bl.house import ROOT, faces, mesh_of

PLAN = json.loads((ROOT / "house/yard.json").read_text()); YARD = np.load(ROOT / "build/blockout/yard.npz"); DRAWN = json.loads((ROOT / "build/blockout/yard.json").read_text())
OUT = dict(atlas="outside"); _g = DRAWN["grid"]; _z = YARD["ground"][:, 2].reshape(_g["ny"], _g["nx"]).astype(float); X0, Y0, CELL = _g["x0"], _g["y0"], _g["cell"]


def ground(x, y):
    """How high the measured ground is, just as pipeline/blockout.py has it. Past its edge it goes on level."""
    i, j = min(max((x - X0) / CELL, 0), _g["nx"] - 1.001), min(max((y - Y0) / CELL, 0), _g["ny"] - 1.001); a, b = int(i), int(j); u, v = i - a, j - b; p, q, r, s = _z[b, a], _z[b, a + 1], _z[b + 1, a], _z[b + 1, a + 1]
    return float(p + u * (q - p) + v * (s - q) if u >= v else p + v * (r - p) + u * (s - r))


def area(P): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2
def ccw(P): P = [tuple(p[:2]) for p in P]; return P if area(P) > 0 else P[::-1]


def inside(P, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: hit = not hit
    return hit


def clip(P, Q):
    """The part of polygon P inside the convex polygon Q."""
    Q = ccw(Q); P = list(P)
    for a, b in zip(Q, Q[1:] + Q[:1]):
        if not P: return []
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); out = []
        for p, q in zip(P, P[1:] + P[:1]):
            s, t = side(p), side(q)
            if s >= 0: out.append(p)
            if (s > 0 > t) or (s < 0 < t): k = s / (s - t); out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
        P = out
    clean = []
    for p in P:
        if not clean or math.dist(p, clean[-1]) > 5e-4: clean.append(p)
    while len(clean) > 1 and math.dist(clean[0], clean[-1]) <= 5e-4: clean.pop()
    return clean


def shrink(P, d):
    """Moves every side of a polygon inward by d."""
    P = ccw(P); n = len(P); out = []
    for i in range(n):
        a, b, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % n]); u, v = (b - a).normalized(), (c - b).normalized(); m = Vector((-u.y - v.y, u.x + v.x)); q = m.dot(Vector((-u.y, u.x)))
        out.append(tuple(b + m * (d / max(q, 0.25)))) if q > 1e-6 else out.append(tuple(b))
    return out


def soften(P, sharp=(), reach=2.5, step=0.25):
    """Rounds the corners of an outline into long curves. sharp: places [x, y] that stay corners."""
    P = ccw(P); n = len(P); out = []
    for i in range(n):
        a, b, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % n])
        if any(math.dist(b, s) < 0.02 for s in sharp): out.append(tuple(b)); continue
        r0, r1 = min(reach, (b - a).length * 0.49), min(reach, (c - b).length * 0.49); p, q = b + (a - b).normalized() * r0, b + (c - b).normalized() * r1; m = max(3, int((r0 + r1) / step))
        for k in range(m + 1): t = k / m; out.append(tuple(p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t))
    return out


def loop(P, step=0.12):
    """A smooth closed line through all points, evenly divided."""
    P = [Vector(p) for p in ccw(P)]; n = len(P); L = []
    for k in range(n):
        a, b, c, d = P[k - 1], P[k], P[(k + 1) % n], P[(k + 2) % n]
        for i in range(24): t = i / 24; L.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    run = np.r_[0, np.cumsum([(b - a).length for a, b in zip(L, L[1:] + L[:1])])]; m = max(8, round(run[-1] / step)); at = np.linspace(0, run[-1], m, endpoint=False); q = np.array([tuple(v) for v in L + L[:1]])
    return [tuple(v) for v in np.stack([np.interp(at, run, q[:, k]) for k in (0, 1)], 1).tolist()]


def offset(P, d):
    """An evenly divided closed line moved outward by d, or inward if d is below 0."""
    n = len(P); out = []
    for i in range(n): a, b = Vector(P[i - 2]), Vector(P[(i + 2) % n]); t = (b - a).normalized(); out.append((P[i][0] + t.y * d, P[i][1] - t.x * d))
    return out


def flat(P):
    out = tessellate_polygon([[Vector((*p, 0)) for p in P]]); return [t if area([P[k] for k in t]) > 0 else t[::-1] for t in out]


def fill(P, step, z, holes=()):
    """Triangles that cover a polygon and follow z(x, y)."""
    P = ccw(P); V = [Vector(p) for p in P]; F = [list(range(len(P)))]
    for h in holes: F.append(list(range(len(V), len(V) + len(h)))); V += [Vector(p) for p in h]
    rim = np.array([p for p in P] + [p for h in holes for p in h]); x0, y0 = rim[:len(P)].min(0); x1, y1 = rim[:len(P)].max(0)
    for x in np.arange(math.floor(x0 / step) * step, x1, step):
        for y in np.arange(math.floor(y0 / step) * step, y1, step):
            if inside(P, x, y) and np.hypot(*(rim - (x, y)).T).min() > step * 0.3 and not any(inside(list(h), x, y) for h in holes): V.append(Vector((x, y)))
    v, _, f, *_ = delaunay_2d_cdt(V, [], F[:1], 0, 1e-5); E = [(a, (a + 1) if a + 1 < F[k][-1] + 1 else F[k][0]) for k in range(len(F)) for a in F[k]]; v, _, f, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-5); out = []
    for t in f:
        for i in range(1, len(t) - 1):
            q = [v[t[0]], v[t[i]], v[t[i + 1]]]; c = (q[0] + q[1] + q[2]) / 3
            if abs(area([tuple(p) for p in q])) < 1e-8 or not inside(P, *c) or any(inside(list(h), *c) for h in holes): continue
            q = q if area([tuple(p) for p in q]) > 0 else q[::-1]; out.append([(p.x, p.y, z(p.x, p.y)) for p in q])
    return np.array(out, np.float32).reshape(-1, 3, 3)


def tile(s, P, z, thick, cut_, uv, fit=1.0):
    """A flat stone with softly cut upper edges in a Sheet. z(x, y): the height of its top."""
    P = ccw(P); I = shrink(P, cut_)
    if len(P) < 3 or area(I) < 1e-5 or area(I) > area(P): return
    top = [(*p, z(*p)) for p in I]; rim = [(*p, z(*p) - cut_ * 0.8) for p in P]; low = [(*p, z(*p) - thick) for p in P]; wide = [(*p, low[i][2]) for i, p in enumerate(shrink(P, -0.0015))]; up = lambda q, i: (q[0], q[1], top[i][2])
    if any((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-7 for a, b, c in zip(I[-1:] + I, I, I[1:] + I[:1])): [s.face([top[k] for k in t], [uv(*I[k]) for k in t]) for t in flat(I)]
    elif len(P) <= 4: s.face(top, [uv(*p) for p in I])
    else: m = tuple(sum(c) / len(I) for c in zip(*I)); [s.face([(*m, z(*m)), top[i], top[(i + 1) % len(I)]], [uv(*m), uv(*I[i]), uv(*I[(i + 1) % len(I)])]) for i in range(len(I))]
    for i in range(len(P)):
        j = (i + 1) % len(P)
        if math.dist(P[i], P[j]) < 1e-3: continue
        s.face([rim[i], rim[j], top[j], top[i]], [uv(*P[i]), uv(*P[j]), uv(*I[j]), uv(*I[i])], [up(rim[i], i), up(rim[j], j), top[j], top[i]])
        s.face([low[i], low[j], rim[j], rim[i]], [uv(*I[i]), uv(*I[j]), uv(*P[j]), uv(*P[i])], [(*wide[i][:2], top[i][2]), (*wide[j][:2], top[j][2]), up(rim[j], j), up(rim[i], i)])


def bars(parts):
    """Triangles of many straight square bars [(from, to, width, depth, along which way the width goes), ...]. Upright if None."""
    out = []
    for a, b, w, d, way in parts:
        a, b = Vector(a), Vector(b); t = (b - a).normalized(); x = Vector(way) if way is not None else Vector((1, 0, 0)); x = (x - t * x.dot(t)).normalized(); y = t.cross(x); q = [x * (i * w / 2) + y * (j * d / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        A, B = [tuple(a + v) for v in q], [tuple(b + v) for v in q]
        for i in range(4): j = (i + 1) % 4; out += [[A[i], A[j], B[j]], [A[i], B[j], B[i]]]
        out += [[A[0], A[2], A[1]], [A[0], A[3], A[2]], [B[0], B[1], B[2]], [B[0], B[2], B[3]]]
    return np.array(out, np.float32)
