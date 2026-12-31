"""Houses for the far side of the street: real parts at the detail that can be seen from 15 m and more. Units: meters. The front faces -Y.

A Builder collects faces by material. Laps, bricks, and shingles are in the pictures, everything thicker than about 1 cm is real.
Walls are drawn on a Side: a along the wall as seen from outside, u the height, out the way out of the wall."""
import math, random
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from bl.common import add, material_spec

TRIM, GLASS, DARK, BRICK, CONCRETE, BLACK, SHADE, CURTAIN = "vinyl-trim-white", "glass-clear", "paint-17191c", "brick-red-mixed", "concrete-slab-gray", "paint-black-wood", "bulb-warm", "paint-aaa69b"
V = Vector


class Side:
    """An upright wall seen from outside."""
    def __init__(self, at, along): self.at, self.a = V(at), V(along).normalized(); self.u = V((0, 0, 1)); self.n = self.a.cross(self.u)
    def __call__(self, a, u, out=0.0): return self.at + self.a * a + self.u * u + self.n * out


class Builder:
    def __init__(self, siding, roof, seed=1):
        self.siding, self.roof, self.rnd = siding, roof, random.Random(seed); self.parts, self.glass, self.night, self.walls = {}, [], [], {}

    # ---------------------------------------------------------------- faces
    def face(self, mat, pts, uv): self.parts.setdefault(mat, []).append(([tuple(p) for p in pts], [tuple(q) for q in uv]))

    def flat(self, mat, pts, shift=(0, 0)):
        """A flat face with its picture laid on by its main direction."""
        p = [V(q) for q in pts]; n = (p[1] - p[0]).cross(p[2] - p[1]); k = max(range(3), key=lambda i: abs(n[i])); i, j = [(1, 2), (0, 2), (0, 1)][k]; su, sv = material_spec(mat).get("size_m", [1, 1]); self.face(mat, p, [(q[i] / su + shift[0], q[j] / sv + shift[1]) for q in p])

    def block(self, F, a0, a1, u0, u1, o0, o1, mat, skip="b", turn=False):
        """A box on a wall. skip: b back, f front, l left, r right, t top, d underside."""
        P = lambda a, u, o: F(a, u, o); s = self.rnd.random(); q = dict(f=[(a0, u0, o1), (a1, u0, o1), (a1, u1, o1), (a0, u1, o1)], b=[(a1, u0, o0), (a0, u0, o0), (a0, u1, o0), (a1, u1, o0)], l=[(a0, u0, o0), (a0, u0, o1), (a0, u1, o1), (a0, u1, o0)], r=[(a1, u0, o1), (a1, u0, o0), (a1, u1, o0), (a1, u1, o1)], t=[(a0, u1, o1), (a1, u1, o1), (a1, u1, o0), (a0, u1, o0)], d=[(a0, u0, o0), (a1, u0, o0), (a1, u0, o1), (a0, u0, o1)])
        for k, c in q.items():
            if k not in skip: self.flat(mat, [P(*p) for p in c], (s, s))

    def box(self, lo, hi, mat, skip="d"):
        """A box in the space of the house, seen from the front."""
        self.block(Side((0, 0, 0), (1, 0, 0)), lo[0], hi[0], lo[2], hi[2], -hi[1], -lo[1], mat, skip)

    def wall(self, F, outline, holes=(), mat=None, out=0.0):
        """A wall with openings. Laps run through at the same height on all walls."""
        mat = mat or self.siding; loops = [[V(p) for p in outline]] + [[V(p) for p in ((a0, u0), (a1, u0), (a1, u1), (a0, u1))] for a0, a1, u0, u1 in holes]; pts, edges = [], []; su, sv = material_spec(mat).get("size_m", [1, 1]); s = self.rnd.random()
        for l in loops: k = len(pts); pts += l; edges += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
        def inside(p):
            hit = False
            for a, c in zip(outline, outline[1:] + outline[:1]):
                if (a[1] > p.y) != (c[1] > p.y) and p.x < (c[0] - a[0]) * (p.y - a[1]) / (c[1] - a[1]) + a[0]: hit = not hit
            return hit and not any(a0 < p.x < a1 and u0 < p.y < u1 for a0, a1, u0, u1 in holes)
        got, _, tris, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-6)
        for t in tris:
            q = [got[i] for i in t]; area = (q[1] - q[0]).cross(q[2] - q[1])
            if abs(area) < 1e-9 or not inside(sum(q, V((0, 0))) / 3): continue
            q = q if area > 0 else q[::-1]; self.face(mat, [F(p.x, p.y, out) for p in q], [(p.x / su + s, p.y / sv) for p in q])

    # ---------------------------------------------------------------- openings
    def casing(self, F, a0, a1, u0, u1, w=0.09, sill=True, head=True, foot=False):
        b = self.block; b(F, a0 - w, a0, u0, u1, 0, 0.024, TRIM, "btd" if head and not foot else "b"); b(F, a1, a1 + w, u0, u1, 0, 0.024, TRIM, "btd" if head and not foot else "b"); b(F, a0 - w, a1 + w, u1, u1 + w * 1.15, 0, 0.026, TRIM)
        if head: b(F, a0 - w - 0.025, a1 + w + 0.025, u1 + w * 1.15, u1 + w * 1.15 + 0.03, 0, 0.055, TRIM)
        if sill: b(F, a0 - w - 0.02, a1 + w + 0.02, u0 - 0.045, u0, 0, 0.055, TRIM)
        for q in ([(a0, u0, 0.02), (a0, u0, -0.1), (a0, u1, -0.1), (a0, u1, 0.02)], [(a1, u0, -0.1), (a1, u0, 0.02), (a1, u1, 0.02), (a1, u1, -0.1)], [(a0, u1, -0.1), (a1, u1, -0.1), (a1, u1, 0.02), (a0, u1, 0.02)], [(a0, u0, 0.02), (a1, u0, 0.02), (a1, u0, -0.1), (a0, u0, -0.1)]): self.flat(TRIM, [F(*p) for p in q])

    def sash(self, F, a0, a1, u0, u1, o, bars=(3, 2), rail=0.045):
        b = self.block; t = 0.03; b(F, a0, a0 + rail, u0, u1, o - t, o, TRIM, "btdl"); b(F, a1 - rail, a1, u0, u1, o - t, o, TRIM, "btdr"); b(F, a0 + rail, a1 - rail, u0, u0 + rail * 1.25, o - t, o, TRIM, "blrd"); b(F, a0 + rail, a1 - rail, u1 - rail, u1, o - t, o, TRIM, "blr")
        x0, x1, y0, y1 = a0 + rail, a1 - rail, u0 + rail * 1.25, u1 - rail; self.glass.append([F(p, q, o - 0.017) for p, q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]); m = 0.0095
        for i in range(1, bars[0]): x = x0 + (x1 - x0) * i / bars[0]; b(F, x - m, x + m, y0, y1, o - 0.017, o - 0.004, TRIM, "btd")
        for i in range(1, bars[1]): y = y0 + (y1 - y0) * i / bars[1]; b(F, x0, x1, y - m, y + m, o - 0.017, o - 0.0045, TRIM, "blr")

    def behind(self, F, a0, a1, u0, u1, look):
        """What is seen through the glass: a dark room, and curtains, a half drawn shade, or a full one that glows in the evening."""
        d = -0.38
        for q in ([(a0, u0, d), (a1, u0, d), (a1, u1, d), (a0, u1, d)], [(a0, u0, -0.1), (a0, u0, d), (a0, u1, d), (a0, u1, -0.1)], [(a1, u0, d), (a1, u0, -0.1), (a1, u1, -0.1), (a1, u1, d)], [(a0, u1, d), (a1, u1, d), (a1, u1, -0.1), (a0, u1, -0.1)], [(a0, u0, -0.1), (a1, u0, -0.1), (a1, u0, d), (a0, u0, d)]): self.flat(DARK, [F(*p) for p in q])
        w, r = a1 - a0, self.rnd
        if look == "night":                                       # drawn curtains in soft folds
            n = max(8, round(w / 0.075)); x = [a0 + w * i / n + (r.uniform(-0.012, 0.012) if 0 < i < n else 0) for i in range(n + 1)]; o = [-0.15 - 0.034 * (i % 2) - r.uniform(0, 0.008) for i in range(n + 1)]; self.night.append([[F(x[i], u0, o[i]), F(x[i + 1], u0, o[i + 1]), F(x[i + 1], u1, o[i + 1]), F(x[i], u1, o[i])] for i in range(n)]); return
        if look == "shade": y = u1 - (u1 - u0) * r.uniform(0.28, 0.5); self.flat(CURTAIN, [F(*p) for p in ((a0 + 0.01, y, -0.13), (a1 - 0.01, y, -0.13), (a1 - 0.01, u1, -0.13), (a0 + 0.01, u1, -0.13))])
        if look == "curtains":
            for x0, way in ((a0, 1), (a1, -1)):                    # soft folds, pulled back a little further down
                n = 6; span = w * r.uniform(0.20, 0.27); top = [(x0 + way * span * i / n, -0.17 - 0.028 * (i % 2)) for i in range(n + 1)]; low = [(x0 + way * span * 0.72 * i / n, -0.17 - 0.028 * (i % 2)) for i in range(n + 1)]
                for (p, o), (q, k), (s, _), (t, _) in zip(top, top[1:], low, low[1:]):
                    f = [F(s, u0, o), F(t, u0, k), F(q, u1, k), F(p, u1, o)]; self.flat(CURTAIN, f if way > 0 else f[::-1])

    def window(self, F, a, u, w=0.86, h=1.42, bars=(3, 2), look="curtains", shutters=None, kind="double", sill=True):
        """a: its middle, u: its lower edge. Returns the hole for the wall."""
        a0, a1, u0, u1 = a - w / 2, a + w / 2, u, u + h; self.casing(F, a0, a1, u0, u1, sill=sill); m = u0 + h * 0.5
        if kind == "double": self.sash(F, a0, a1, m - 0.02, u1, -0.022, bars); self.sash(F, a0, a1, u0, m + 0.025, -0.055, bars)
        elif kind == "one": self.sash(F, a0, a1, u0, u1, -0.03, bars)
        self.behind(F, a0, a1, u0, u1, look)
        if shutters:
            for x in (a0 - 0.115 - 0.36, a1 + 0.115): self.shutter(F, x, x + 0.36, u0 - 0.03, u1 + 0.08, shutters)
        return (a0, a1, u0, u1)

    def panel(self, F, a0, a1, u0, u1, o, mat, edge=0.03, deep=0.012):
        """A sunk field with sloping sides, for doors and shutters. The surrounding face has to leave it open."""
        A = [(a0, u0), (a1, u0), (a1, u1), (a0, u1)]; B = [(a0 + edge, u0 + edge), (a1 - edge, u0 + edge), (a1 - edge, u1 - edge), (a0 + edge, u1 - edge)]
        for i in range(4): j = (i + 1) % 4; self.flat(mat, [F(*A[i], o), F(*A[j], o), F(*B[j], o - deep), F(*B[i], o - deep)])
        self.flat(mat, [F(*p, o - deep) for p in B])

    def leaf(self, F, a0, a1, u0, u1, o, mat, fields, edge=0.03, deep=0.012):
        """A flat board with sunk fields."""
        self.wall(F, [(a0, u0), (a1, u0), (a1, u1), (a0, u1)], fields, mat, o)
        for f in fields: self.panel(F, *f, o, mat, edge, deep)

    def shutter(self, F, a0, a1, u0, u1, mat):
        self.block(F, a0, a1, u0, u1, 0, 0.03, mat, "bf"); m = u0 + (u1 - u0) * 0.42; self.leaf(F, a0, a1, u0, u1, 0.03, mat, [(a0 + 0.055, a1 - 0.055, u0 + 0.07, m - 0.03), (a0 + 0.055, a1 - 0.055, m + 0.03, u1 - 0.07)])

    def door(self, F, a, u, mat, w=0.92, h=2.06, lites=0, side=(), transom=False):
        """A front door with casing, four sunk panels, and a row of small panes on top. side: narrow windows left (-1) and right (1)."""
        a0, a1, u1 = a - w / 2, a + w / 2, u + h; l0, r1 = a0, a1
        for s in side:
            x0, x1 = (a0 - 0.40, a0 - 0.08) if s < 0 else (a1 + 0.08, a1 + 0.40); self.block(F, *((x1, a0) if s < 0 else (a1, x0)), u, u1, -0.1, 0.02, TRIM); self.sash(F, x0, x1, u + 0.55, u1, -0.03, (1, 4), 0.035); self.flat(TRIM, [F(x0, u, -0.03), F(x1, u, -0.03), F(x1, u + 0.55, -0.03), F(x0, u + 0.55, -0.03)]); self.behind(F, x0, x1, u + 0.55, u1, "shade"); l0, r1 = min(l0, x0), max(r1, x1)
        top = u1
        if transom: self.block(F, l0, r1, u1, u1 + 0.06, -0.1, 0.02, TRIM); top = u1 + 0.36; self.sash(F, l0, r1, u1 + 0.06, top, -0.03, (5, 1), 0.035); self.behind(F, l0, r1, u1 + 0.06, top, "")
        self.casing(F, l0, r1, u, top, w=0.13, sill=False); o = -0.05; m = 0.12; mid = (a0 + a1) / 2; rows = [(u + 0.22, u + 0.80), (u + 0.95, u + 1.48)] + ([(u + 1.60, u1 - 0.13)] if not lites else []); fields = [(x0, x1, y0, y1) for y0, y1 in rows for x0, x1 in ((a0 + m, mid - 0.05), (mid + 0.05, a1 - m))]; pane = [(a0 + m, a1 - m, u + 1.60, u1 - 0.12)] if lites else []
        self.wall(F, [(a0, u), (a1, u), (a1, u1), (a0, u1)], fields + pane, mat, o)
        for f in fields: self.panel(F, *f, o, mat, 0.03, 0.014)
        for x0, x1, y0, y1 in pane:
            self.glass.append([F(p, q, o - 0.01) for p, q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]); self.behind(F, x0, x1, y0, y1, "")
            for i in range(1, lites): x = x0 + (x1 - x0) * i / lites; self.block(F, x - 0.012, x + 0.012, y0, y1, o - 0.01, o + 0.003, mat, "btd")
        self.block(F, a1 - 0.09, a1 - 0.045, u + 0.93, u + 1.06, o, o + 0.055, BLACK); self.block(F, l0 - 0.02, r1 + 0.02, u - 0.05, u, -0.1, 0.10, CONCRETE); return (l0, r1, u, top)

    def garage(self, F, a0, a1, u, h, cols=4, rows=4, lites=True):
        """An overhead door: rows of sunk panels, the upper row with panes."""
        o = -0.09; u1 = u + h; self.casing(F, a0, a1, u, u1, w=0.12, sill=False, head=False); cw, rh = (a1 - a0) / cols, h / rows; fields, panes = [], []
        for r in range(rows):
            for c in range(cols): (panes if lites and r == rows - 1 else fields).append((a0 + c * cw + 0.07, a0 + (c + 1) * cw - 0.07, u + r * rh + 0.085, u + (r + 1) * rh - 0.085))
        for r in range(rows):                                      # a fine groove between the sections
            y0, y1 = u + r * rh + (0.004 if r else 0), u + (r + 1) * rh; mine = [f for f in fields + panes if y0 < f[2] < y1]; self.wall(F, [(a0, y0), (a1, y0), (a1, y1), (a0, y1)], mine, TRIM, o)
            if r: self.flat(DARK, [F(a0, y0 - 0.004, o - 0.002), F(a1, y0 - 0.004, o - 0.002), F(a1, y0, o - 0.002), F(a0, y0, o - 0.002)])
        for f in fields: self.panel(F, *f, o, TRIM, 0.028, 0.010)
        for x0, x1, y0, y1 in panes:
            self.glass.append([F(p, q, o - 0.012) for p, q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]); self.flat(DARK, [F(p, q, o - 0.09) for p, q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
            for q in ([(x0, y0, o), (x1, y0, o), (x1, y0, o - 0.09), (x0, y0, o - 0.09)], [(x0, y0, o), (x0, y0, o - 0.09), (x0, y1, o - 0.09), (x0, y1, o)], [(x1, y0, o - 0.09), (x1, y0, o), (x1, y1, o), (x1, y1, o - 0.09)]): self.flat(TRIM, [F(*p) for p in q])
            m = (x0 + x1) / 2; self.block(F, m - 0.011, m + 0.011, y0, y1, o - 0.012, o, TRIM, "btd"); m = (y0 + y1) / 2; self.block(F, x0, x1, m - 0.011, m + 0.011, o - 0.012, o - 0.001, TRIM, "blr")
        return (a0, a1, u, u1)

    # ---------------------------------------------------------------- roof and trim
    def corner(self, x, y, sx, sy, z0, z1, w=0.10, t=0.024):
        """The boards on an outside corner. sx, sy: the way out."""
        X, Y = sorted((x - sx * w, x + sx * t)), sorted((y - sy * w, y + sy * t)); self.box((X[0], Y[0], z0), (X[1], Y[1], z1), TRIM, "d")

    def slope(self, low0, low1, top1, top0, mat=None, lift=0.0):
        """A piece of roof: lower edge from low0 to low1 as seen from outside, upper edge from top0 to top1. Courses start at the lower edge."""
        mat = mat or self.roof; p = [V(q) for q in (low0, low1, top1, top0)]; a = (p[1] - p[0]).normalized(); n = a.cross(p[3] - p[0]).normalized(); up = n.cross(a); su, sv = material_spec(mat).get("size_m", [1, 1]); s = self.rnd.random(); p = [q + n * lift for q in p]; self.face(mat, p, [((q - p[0]).dot(a) / su + s, (q - p[0]).dot(up) / sv) for q in p]) if (p[2] - p[3]).length > 1e-4 else self.face(mat, p[:3], [((q - p[0]).dot(a) / su + s, (q - p[0]).dot(up) / sv) for q in p[:3]])

    def gable(self, x0, x1, y0, y1, eave, pitch, over=0.35, rake=0.22, along="x", sides=(-1, 1), ends=(0, 1), gutter=True, thick=0.17, front=None):
        """A roof with its ridge along x or y over a block whose walls end at `eave`. Boxed eaves, boards along the slopes, gutters. sides: which slopes, ends: which ends stand free. front: how far the eave and gutter toward the street reach, where another part of the house takes over. Returns the height of the ridge."""
        if along == "x": M, c, half, l0, l1 = (lambda l, c_, z: V((l, c_, z))), (y0 + y1) / 2, (y1 - y0) / 2, x0, x1
        else: M, c, half, l0, l1 = (lambda l, c_, z: V((-c_, l, z))), -(x0 + x1) / 2, (x1 - x0) / 2, y0, y1        # the same roof turned by a quarter: l runs along y, c_ along -x
        e0, e1 = l0 - (rake if 0 in ends else 0), l1 + (rake if 1 in ends else 0); base = eave + thick; ridge = base + pitch * (half + over); k = math.sqrt(1 + pitch * pitch)
        for s in sides:                                              # s -1: the slope toward -c
            E, C = c + s * (half + over), c; P = lambda l, d, z: M(l, c + s * d, z); d1 = half + over; order = (lambda q: q) if s < 0 else (lambda q: q[::-1]); drip = 0.03
            low, top = [P(e0, d1 + drip, base - pitch * drip + 0.012), P(e1, d1 + drip, base - pitch * drip + 0.012)], [P(e1, 0, ridge + 0.012), P(e0, 0, ridge + 0.012)]
            if s > 0: low, top = low[::-1], top[::-1]
            self.slope(low[0], low[1], top[0], top[1])
            f = lambda q, m=TRIM: self.flat(m, order([P(*p) for p in q]))
            f([(e0, d1 + drip, base - pitch * drip - 0.01), (e1, d1 + drip, base - pitch * drip - 0.01), (e1, d1 + drip, base - pitch * drip + 0.012), (e0, d1 + drip, base - pitch * drip + 0.012)], self.roof)        # the cut edge of the shingles
            keep = e0, e1
            if front and s < 0: e0, e1 = front
            f([(e0, d1, eave - 0.02), (e1, d1, eave - 0.02), (e1, d1, base), (e0, d1, base)]); f([(e0, half - 0.01, eave), (e1, half - 0.01, eave), (e1, d1, eave), (e0, d1, eave)])
            if gutter:                                               # a trough with a sloping front
                g = 0.115; t = base - 0.035; f([(e0, d1 + 0.07, t - g), (e1, d1 + 0.07, t - g), (e1, d1 + g, t), (e0, d1 + g, t)]); f([(e0, d1, t - g), (e1, d1, t - g), (e1, d1 + 0.07, t - g), (e0, d1 + 0.07, t - g)]); f([(e0, d1 + 0.02, t - 0.02), (e0, d1 + g, t), (e1, d1 + g, t), (e1, d1 + 0.02, t - 0.02)], DARK)
                for l, w in ((e0, 1), (e1, -1)): q = [P(l, d1, t - g), P(l, d1 + 0.07, t - g), P(l, d1 + g, t), P(l, d1, t)]; self.flat(TRIM, order(q if w < 0 else q[::-1]))
            e0, e1 = keep
            for i, (l, wall) in enumerate(((e0, l0), (e1, l1))):     # boards along the slopes, both faces, and the soffit between them and the wall
                if i not in ends: continue
                w = -1 if i == 0 else 1; h = 0.17; A = [(l, d1, base - h), (l, 0, ridge - h), (l, 0, ridge), (l, d1, base)]; q = [P(*p) for p in A]; self.flat(TRIM, order(q if w < 0 else q[::-1]))
                q = [P(l, d1, base - h), P(wall, d1, base - h), P(wall, 0, ridge - h), P(l, 0, ridge - h)]; self.flat(TRIM, order(q if w > 0 else q[::-1]))
                q = [P(l, d1 + drip, base - pitch * drip - 0.012), P(l, 0, ridge - 0.012), P(l, 0, ridge + 0.012), P(l, d1 + drip, base - pitch * drip + 0.012)]; self.flat(self.roof, order(q if w < 0 else q[::-1]), (0.3, 0.1))
                q = [P(l, half - 0.02, eave), P(l, d1, eave - 0.02), P(l, d1, base - h * 0.9), P(l, half - 0.02, base - h * 0.9 + pitch * over)]; self.flat(TRIM, order(q if w > 0 else q[::-1]))
                q = [P(wall, half + 0.005, eave), P(wall, d1, eave), P(wall, d1, base - h), P(wall, half, base - h + pitch * over)]; self.flat(TRIM, order(q if w > 0 else q[::-1]))
        for s in sides:                                              # the caps on the ridge
            P = lambda l, d, z: M(l, c + s * d, z); q = [P(e0, 0.15, ridge - 0.15 * pitch + 0.030), P(e1, 0.15, ridge - 0.15 * pitch + 0.030), P(e1, 0, ridge + 0.034), P(e0, 0, ridge + 0.034)]; self.flat(self.roof, q if s < 0 else q[::-1], (0.2, 0.4))
            q = [P(e0, 0.15, ridge - 0.15 * pitch + 0.010), P(e1, 0.15, ridge - 0.15 * pitch + 0.010), P(e1, 0.15, ridge - 0.15 * pitch + 0.030), P(e0, 0.15, ridge - 0.15 * pitch + 0.030)]; self.flat(self.roof, q if s < 0 else q[::-1], (0.1, 0.1))
        return ridge

    def spout(self, x, y, sx, sy, top, over, z0):
        """A downspout beside a corner: from the gutter back to the wall, down, and out. sx: which way along the wall it stands from the corner, sy: the way out."""
        a, b = 0.035, 0.05; m = lambda q: (q[0], q[1], q[2]); X = x + sx * 0.17; w0, w1 = y + sy * 0.025, y + sy * 0.10; lo = lambda p, q: (min(p, q)); hi = lambda p, q: max(p, q)
        self.box((X - a, lo(w0, w1), z0 + 0.15), (X + a, hi(w0, w1), top - 0.30), TRIM, ""); e0, e1 = y + sy * (over + 0.02), y + sy * (over + 0.085); f = lambda q: self.flat(TRIM, q)
        for s in (-1, 1): q = [V((X + s * a, w0, top - 0.30)), V((X + s * a, w1, top - 0.30)), V((X + s * a, e1, top - 0.04)), V((X + s * a, e0, top - 0.04))]; f(q if s * sy < 0 else q[::-1])
        for p, q, s in ((w0, e0, -1), (w1, e1, 1)): r = [V((X - a, p, top - 0.30)), V((X + a, p, top - 0.30)), V((X + a, q, top - 0.04)), V((X - a, q, top - 0.04))]; f(r if s * sy < 0 else r[::-1])
        self.box((X - a, lo(w0, y + sy * 0.38), z0 + 0.08), (X + a, hi(w0, y + sy * 0.38), z0 + 0.15), TRIM, "")

    def chimney(self, x0, x1, y0, y1, z0, z1):
        self.box((x0, y0, z0), (x1, y1, z1 - 0.20), BRICK); c = 0.035; self.box((x0 - c, y0 - c, z1 - 0.20), (x1 + c, y1 + c, z1 - 0.065), BRICK, ""); self.box((x0 - 0.06, y0 - 0.06, z1 - 0.065), (x1 + 0.06, y1 + 0.06, z1), CONCRETE, ""); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        self.box((mx - 0.14, my - 0.14, z1), (mx + 0.14, my + 0.14, z1 + 0.26), BRICK); self.box((mx - 0.10, my - 0.10, z1 + 0.255), (mx + 0.10, my + 0.10, z1 + 0.262), DARK)

    def lantern(self, F, a, u):
        self.block(F, a - 0.05, a + 0.05, u - 0.06, u + 0.06, 0, 0.02, BLACK); self.block(F, a - 0.012, a + 0.012, u + 0.09, u + 0.12, 0, 0.13, BLACK, ""); self.block(F, a - 0.065, a + 0.065, u + 0.05, u + 0.09, 0.05, 0.18, BLACK, ""); self.block(F, a - 0.05, a + 0.05, u - 0.13, u - 0.115, 0.065, 0.165, BLACK, ""); self.block(F, a - 0.038, a + 0.038, u - 0.115, u + 0.05, 0.077, 0.153, CURTAIN, "")

    def post(self, x, y, z0, z1, t=0.15):
        h = t / 2; self.box((x - h, y - h, z0), (x + h, y + h, z1), TRIM, "dt"); q = h + 0.03; self.box((x - q, y - q, z0), (x + q, y + q, z0 + 0.14), TRIM); self.box((x - q, y - q, z1 - 0.12), (x + q, y + q, z1), TRIM, "t")

    def rail(self, a, b, z, h=0.92, step=0.125, mat=TRIM):
        """A railing between two points: rails and thin square sticks."""
        a, b = V((*a, 0)), V((*b, 0)); L = (b - a).length; F = Side(a, b - a); self.block(F, 0, L, z + h - 0.05, z + h, -0.035, 0.035, mat, ""); self.block(F, 0, L, z + 0.09, z + 0.13, -0.02, 0.02, mat, ""); n = max(1, round(L / step))
        for i in range(1, n): x = L * i / n; self.block(F, x - 0.016, x + 0.016, z + 0.13, z + h - 0.05, -0.016, 0.016, mat, "td")

    def steps(self, x0, x1, y, z0, z1, mat=CONCRETE, deep=0.30, land=1.1):
        """A stoop in front of a door: a landing and steps down toward -Y."""
        n = max(1, math.ceil((z1 - z0) / 0.19)); r = (z1 - z0) / n; self.box((x0, y - land, z0 - 0.3), (x1, y, z1), mat)
        for i in range(1, n): self.box((x0, y - land - deep * i, z0 - 0.3), (x1, y - land - deep * (i - 1), z1 - r * i), mat)

    # ---------------------------------------------------------------- whole parts
    def sides(self, x0, x1, y0, y1): return dict(front=Side((0, y0, 0), (1, 0, 0)), back=Side((0, y1, 0), (-1, 0, 0)), left=Side((x0, 0, 0), (0, -1, 0)), right=Side((x1, 0, 0), (0, 1, 0)))

    def peak(self, a0, a1, z0, eave, pitch, over, thick=0.17):
        """The outline of a wall under a gable."""
        m, h = (a0 + a1) / 2, (a1 - a0) / 2; e = eave + thick + pitch * over - 0.07; return [(a0, z0), (a1, z0), (a1, e), (m, e + pitch * h), (a0, e)]

    def body(self, x0, x1, y0, y1, eave, holes, roof=None, foot=0.32, below=-0.7, along="x", corners=((-1, -1), (1, -1), (1, 1), (-1, 1)), skip=(), frieze=True):
        """Four walls on a foundation, with corner boards and a board below the eaves. holes: {side: [...]}. roof: (pitch, over) of a gable, for the pointed walls."""
        S = self.sides(x0, x1, y0, y1); span = dict(front=(x0, x1), back=(-x1, -x0), left=(-y1, -y0), right=(y0, y1)); point = ("left", "right") if along == "x" else ("front", "back")
        for k, F in S.items():
            if k in skip: continue
            a0, a1 = span[k]; h = holes.get(k, []); high = [q for q in h if q[2] > foot]; low = [(q[0], q[1], q[2], q[3]) for q in h if q[2] <= foot]; base = [(a0, foot)]
            for q in sorted(low): base += [(q[0], foot), (q[0], q[3]), (q[1], q[3]), (q[1], foot)]      # doors reach down to the edge of the siding
            top = [p for p in self.peak(a0, a1, foot, eave, *roof)][2:] if roof and k in point else [(a1, eave), (a0, eave)]; self.wall(F, base + [(a1, foot)] + top, high)
            f = [(a0, below)]
            self.wall(F, [(a0, below), (a1, below), (a1, foot + 0.01), (a0, foot + 0.01)] if not low else sum(([(q[0], foot + 0.01), (q[0], q[2] - 0.05), (q[1], q[2] - 0.05), (q[1], foot + 0.01)] for q in sorted(low)[::-1]), [(a0, below), (a1, below), (a1, foot + 0.01)])[:3] + sum(([(q[1], foot + 0.01), (q[1], q[2] - 0.05), (q[0], q[2] - 0.05), (q[0], foot + 0.01)] for q in sorted(low)[::-1]), []) + [(a0, foot + 0.01)], (), CONCRETE, -0.015)
            if frieze and not (roof and k in point): self.block(F, a0, a1, eave - 0.19, eave, 0, 0.022, TRIM, "bt")
        for sx, sy in corners: self.corner(x0 if sx < 0 else x1, y0 if sy < 0 else y1, sx, sy, foot - 0.02, eave)
        return S

    def dormer(self, x, w, y, eave, pitch, back, low, shutters=None, look="curtains", over=0.14, h=1.12):
        """A small house on the roof, its face at y. back: how far its ridge runs into the roof. low: where its walls end, below the roof."""
        S = self.sides(x - w / 2, x + w / 2, y, back); u = eave - h - 0.20; hole = self.window(S["front"], x, u, w - 0.62, h, look=look); self.wall(S["front"], self.peak(x - w / 2, x + w / 2, low, eave, pitch, over, 0.11), [hole])
        self.wall(S["right"], [(y, low), (back, low), (back, eave + 0.02), (y, eave + 0.02)]); self.wall(S["left"], [(-back, low), (-y, low), (-y, eave + 0.02), (-back, eave + 0.02)])
        for s in (-1, 1): self.corner(x + s * w / 2, y, s, -1, low, eave, 0.08)
        self.gable(x - w / 2, x + w / 2, y, back, eave, pitch, over, 0.12, "y", ends=(0,), gutter=False, thick=0.11)

    # ---------------------------------------------------------------- done
    def make(self, name="house"):
        mats = sorted(self.parts); v, f, uv, mi = [], [], [], []
        for k, m in enumerate(mats):
            for p, q in self.parts[m]: f.append(tuple(range(len(v), len(v) + len(p)))); v += p; uv += q; mi.append(k)
        me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for q in uv for c in q]); o = add(name, me, mats, role="dynamic"); me.polygons.foreach_set("material_index", mi); me.update()
        if self.glass: self.sheet("panes", self.glass, GLASS, "glass")
        for i, q in enumerate(self.night): self.sheet(f"night-window-{i + 1}", q, SHADE, "light")
        print({m: sum(len(p) - 2 for p, _ in self.parts[m]) for m in mats}); return o

    def sheet(self, name, quads, mat, role):
        v = [tuple(p) for q in quads for p in q]; me = bpy.data.meshes.new(name); me.from_pydata(v, [], [tuple(range(4 * i, 4 * i + 4)) for i in range(len(quads))]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for q in quads for p in ((0, 0), (1, 0), (1, 1), (0, 1)) for c in p]); return add(name, me, mat, role=role)
