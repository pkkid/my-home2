"""Tools for the outside of the house: large sheets of small overlapping parts (siding, bricks, shingles, boards) as light meshes.

A Sheet collects flat faces with their texture places and their place in the light map. A Region is a part of a wall or roof as the measured house has it,
openings already cut out. It answers which stretches of a course are wall. Units: meters."""
import json, math, pathlib, random
import bpy, numpy as np
from mathutils import Matrix, Vector
from bl.common import add, material_spec, unroll

THIN = 0.001      # how wide a face that is finer than a texel is in the light map, such as the underside of a lap


class Frame:
    """A plane with a point, a direction along, a direction up, and the way out of the wall."""
    def __init__(self, at, along, up):
        self.at, self.a, self.u = Vector(at), Vector(along).normalized(), Vector(up).normalized(); self.n = self.a.cross(self.u)
    def __call__(self, a, u, out=0.0): return self.at + self.a * a + self.u * u + self.n * out
    def back(self, p): d = Vector(p) - self.at; return d.dot(self.a), d.dot(self.u)


def wall(axis, value, side):
    """The frame of an upright wall, seen from outside. Up is the height in the house, along is x or y, or minus that where the view from outside is mirrored."""
    if axis == "y": return Frame((0, value, 0), (-side, 0, 0), (0, 0, 1))
    return Frame((value, 0, 0), (0, side, 0), (0, 0, 1))


ALONE = [0]      # every part that is laid out by itself gets its own height, far from the house, so that parts are never taken for neighbors


class Sheet:
    def __init__(self): self.v, self.f, self.uv, self.flat, self.part, self.F = [], [], [], [], [], None; self.lit = {}      # lit: faces that are shaded as if they looked another way

    def face(self, pts, uv, flat=None):
        i = len(self.v); self.v += [tuple(p) for p in pts]; self.f.append(tuple(range(i, i + len(pts)))); self.uv += [tuple(q) for q in uv]; self.flat += [tuple(p) for p in (flat or pts)]; self.part.append(self.F)

    def stitch(self):
        """Gives faces that touch along a level line the same points on it. Otherwise every course would be a strip of its own in the light map."""
        lines = {}; level = lambda k, F: (id(F), round(Vector(self.flat[k]).dot(F.u), 5))
        for f, F in zip(self.f, self.part):
            if F:
                for k in f: lines.setdefault(level(k, F), set()).add(round(Vector(self.flat[k]).dot(F.a), 5))
        lines = {k: sorted(v) for k, v in lines.items()}; V, U, L, N = [], [], [], []; import bisect
        for f, F in zip(self.f, self.part):
            i = len(V)
            for a, b in zip(f, f[1:] + f[:1]):
                V.append(self.v[a]); U.append(self.uv[a]); L.append(self.flat[a])
                if not F or level(a, F) != level(b, F): continue
                x0, x1 = Vector(self.flat[a]).dot(F.a), Vector(self.flat[b]).dot(F.a); row = lines[level(a, F)]; lo, hi = min(x0, x1), max(x0, x1); m = row[bisect.bisect_right(row, lo + 3e-4):bisect.bisect_left(row, hi - 3e-4)]
                for x in (m if x1 > x0 else m[::-1]): t = (x - x0) / (x1 - x0); [q.append(tuple(c + (d - c) * t for c, d in zip(w[a], w[b]))) for q, w in ((V, self.v), (U, self.uv), (L, self.flat))]
            N.append(tuple(range(i, len(V))))
        self.v, self.uv, self.flat, self.f = V, U, L, N

    def block(self, lo, hi, place=lambda p: p, uv=None, chamfer=0.0, skip="", scale=1.0, size=(1, 1), at=(0, 0), turn=False):
        """A box with cut edges in its own small space, put into the house by place(). skip: sides left out, from "xXyYzZ". The texture starts at `at` meters.
        In the light map the box is unfolded into one piece."""
        lo, hi = Vector(lo), Vector(hi); c = min(chamfer, min(hi - lo) * 0.45); d = hi - lo; A = max(range(3), key=lambda i: d[i]); B, C = (A + 1) % 3, (A + 2) % 3; ALONE[0] += 1; far = 100 + ALONE[0] * 0.01
        gone = {("xyz".index(k.lower()), int(k.isupper())) for k in skip}; Lx, Lb, Lc = d[A], d[B], d[C]; order = [(C, 1, Lb), (B, 1, Lc), (C, 0, Lb), (B, 0, Lc)]; start = [0.0, Lb, Lb + Lc, 2 * Lb + Lc]      # the four long sides, one after the other
        def corner(s, k): return Vector([(hi[i] if s[i] else lo[i]) - (c if s[i] else -c) * (i != k) for i in range(3)])
        def spot(s, k, side):                                      # where a point lies when the box is unfolded around its long axis. side: which of the four
            ax, up, w = order[side]; o = B if ax == C else C; x = s[A] * Lx; t = s[o] if side in (1, 2) else 1 - s[o]; t = (1 - s[o]) if side in (0, 3) else s[o]; t = {0: s[o], 1: 1 - s[o], 2: 1 - s[o], 3: s[o]}[side]; e = c * (-1 if t else 1)
            if k == ax: return x + (c if not s[A] else -c), start[side] + t * w + e
            if k == A: return x, start[side] + t * w + e
            return x + (c if not s[A] else -c), start[side] + t * w
        def put(pts, side):                                        # pts: (corner, which face it belongs to)
            q = [corner(*p) for p in pts]; f = [spot(*p, side) for p in pts]; return q, [(x, y, far) for x, y in f]
        o0, ex, ey, ez = (Vector(place(Vector(v))) for v in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))); mirrored = (ex - o0).cross(ey - o0).dot(ez - o0) < 0      # place() may turn left into right, and then faces would look inward
        def emit(q, f, want):
            if ((q[1] - q[0]).cross(q[2] - q[1]).dot(want) < 0) != mirrored: q, f = q[::-1], f[::-1]
            self.put(q, place, size, at, turn, f)
        E = lambda i, up: Vector([(1 if up else -1) * (j == i) for j in range(3)]); mk = lambda **k: [k["abc"[(A, B, C).index(i)]] for i in range(3)]
        for side, (ax, up, w) in enumerate(order):
            o = B if ax == C else C; full = lambda sa, so: [{A: sa, ax: up, o: so}[i] for i in range(3)]
            if (ax, up) not in gone:
                q, f = put([(full(0, 0), ax), (full(1, 0), ax), (full(1, 1), ax), (full(0, 1), ax)], side); emit(q, f, E(ax, up))
                if c:
                    for sa in (0, 1):
                        if (A, sa) not in gone: q, f = put([(full(sa, 0), ax), (full(sa, 1), ax), (full(sa, 1), A), (full(sa, 0), A)], side); emit(q, f, E(ax, up) + E(A, sa))
            ax2, up2, w2 = order[(side + 1) % 4]
            if c and (ax, up) not in gone and (ax2, up2) not in gone:      # the cut edge to the next side
                s = lambda sa: [{A: sa, ax: up, ax2: up2}[i] for i in range(3)]; y1 = start[side] + w; y = lambda k: y1 + (-c if k == ax else c); q = [corner(s(0), ax), corner(s(1), ax), corner(s(1), ax2), corner(s(0), ax2)]; f = [(c, y(ax), far), (Lx - c, y(ax), far), (Lx - c, y(ax2), far), (c, y(ax2), far)]; emit(q, f, E(ax, up) + E(ax2, up2))
                for sa in (0, 1):
                    if (A, sa) not in gone: x = c if not sa else Lx - c; q = [corner(s(sa), ax), corner(s(sa), ax2), corner(s(sa), A)]; f = [(x, y(ax), far), (x, y(ax2), far), (0 if not sa else Lx, y1, far)]; emit(q, f, E(ax, up) + E(ax2, up2) + E(A, sa))
        first = next((i for i, (ax, up, w) in enumerate(order) if (ax, up) not in gone), 0); ax, up, w = order[first]; o = B if ax == C else C; other = d[ax]
        for sa in (0, 1):                                           # the two ends hang on the first side
            if (A, sa) in gone: continue
            S_ = [[{A: sa, B: b, C: g}[i] for i in range(3)] for b, g in ((0, 0), (1, 0), (1, 1), (0, 1))]; q = [corner(s, A) for s in S_]; f = []
            for s in S_: (x, y), depth = spot([{A: sa, ax: up, o: s[o]}[i] for i in range(3)], A, first), 0 if s[ax] == up else other - 2 * c; f.append((x + (depth if sa else -depth), y, far))
            emit(q, f, E(A, sa))

    def put(self, q, place, size, at, turn, flat=None):
        n = (q[1] - q[0]).cross(q[2] - q[1]); k = max(range(3), key=lambda i: abs(n[i])); i, j = [(1, 2), (0, 2), (0, 1)][k]
        uv = [((p[i] + at[0]) / size[0], (p[j] + at[1]) / size[1]) if not turn else ((p[j] + at[0]) / size[0], (p[i] + at[1]) / size[1]) for p in q]; self.face([place(p) for p in q], uv, flat)

    def make(self, name, mat, density=1.0, flat=True, **kw):
        """density: how fine this is in the light map compared with everything else, 0.5 is half as many texels per meter. flat: use the places in the light map that were given with each face."""
        if not self.v: return None
        if flat and any(self.part): self.stitch()
        v = np.array(self.v, np.float32); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], self.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(self.uv, np.float32).ravel())      # corners run in the order of the points
        me.update(); o = add(name, me, mat, **kw)
        if kw.get("atlas") and (flat or density != 1): unroll(me, [tuple(c * density for c in p) for p in (self.flat if flat else self.v)])
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
        if self.lit: me.normals_split_custom_set([tuple(self.lit.get(p.index, p.normal)) for p in me.polygons for _ in p.loop_indices])
        return o


class Region:
    """Loose triangles in one plane, answered line by line."""
    def __init__(self, tris, frame, more=(), without=()):
        """more: extra polygons in plane coordinates that belong to it. without: polygons that do not."""
        self.F = frame; self.T = [[frame.back(p) for p in t] for t in tris]
        for q in more: self.T += [[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)]
        self.out = [[[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)] for q in without]; self.levels = sorted({round(p[1], 5) for t in self.T + [t for q in self.out for t in q] for p in t})
        self.low, self.high = self.levels[0], self.levels[-1]

    @staticmethod
    def _spans(tris, u):
        out = []
        for t in tris:
            e = []
            for a, b in zip(t, t[1:] + t[:1]):
                if (a[1] > u) != (b[1] > u): e.append((a[0] + (b[0] - a[0]) * (u - a[1]) / (b[1] - a[1]), a, b))
            if len(e) == 2: e.sort(key=lambda q: q[0]); out.append((e[0], e[1]))
        out.sort(key=lambda s: s[0][0]); m = []
        for s in out:
            if m and s[0][0] < m[-1][1][0] + 2e-3:
                if s[1][0] > m[-1][1][0]: m[-1] = (m[-1][0], s[1])
            else: m.append(s)
        return m

    def rows(self, u0, u1):
        """Pieces of the band between two heights: (height 0, height 1, [(left at 0, left at 1, right at 0, right at 1), ...])"""
        u0, u1 = max(u0, self.low), min(u1, self.high)
        if u1 - u0 < 1e-4: return
        cuts = [u0, *(l for l in self.levels if u0 + 2e-4 < l < u1 - 2e-4), u1]; last = None
        ev = lambda e, u: e[1][0] + (e[2][0] - e[1][0]) * (u - e[1][1]) / (e[2][1] - e[1][1])
        for a, b in zip(cuts, cuts[1:]):
            mid = (a + b) / 2; s = self._spans(self.T, mid)
            for hole in self.out:
                h = self._spans(hole, mid); n = []
                for l, r in s:
                    for hl, hr in h:
                        if hr[0] <= l[0] or hl[0] >= r[0]: continue
                        if hl[0] > l[0]: n.append((l, hl))
                        l = hr
                        if l[0] >= r[0]: break
                    if l[0] < r[0]: n.append((l, r))
                s = n
            now = [(ev(l, a), ev(l, b), ev(r, a), ev(r, b)) for l, r in s if r[0] - l[0] > 1e-3]
            if last and len(last[2]) == len(now) and all(abs(p[0] - p[1]) + abs(p[2] - p[3]) + abs(q[0] - q[1]) + abs(q[2] - q[3]) + abs(p[1] - q[0]) + abs(p[3] - q[2]) < 1e-4 for p, q in zip(last[2], now)): last = (last[0], b, now); continue      # still the same upright edges
            if last: yield last
            last = (a, b, now)
        if last: yield last


def coplanar(tris, normal, value, tol=0.012):
    """The triangles that lie in one plane of the measured house."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); w = np.array(normal, float); w /= np.linalg.norm(w); return tris[((n @ w) > 0.9995) & (np.abs(tris.mean(1) @ w - value) < tol)]


def siding(sheet, region, u0, u1, pitch, bottom, deep, rnd, seams=True, size=(2.048, 1.024)):
    """Laps: each course leans out toward its lower edge and shades the one below. Panels are two courses high and overlap at their ends."""
    F = sheet.F = region.F; k0 = math.floor((max(u0, region.low) - bottom) / pitch + 1e-6); k1 = math.ceil((min(u1, region.high) - bottom) / pitch - 1e-6); panel = {}
    for k in range(k0, k1):
        c0 = bottom + k * pitch; pair = k // 2
        if pair not in panel: panel[pair] = (rnd.uniform(0, 3.66), rnd.random(), rnd.random())
        lean = lambda u: 0.003 + deep * (1 - (u - c0) / pitch); flat = lambda u: u + (k + 1) * THIN; shift, ju, jv = panel[pair]
        for a, b, spans in region.rows(max(c0, u0), min(c0 + pitch, u1)):
            for l0, l1, r0, r1 in spans:
                lo, hi = min(l0, l1), max(r0, r1); marks = [m for i in range(-6, 8) if lo + 0.12 < (m := shift + i * 3.66) < hi - 0.12 and max(l0, l1) + 0.1 < m < min(r0, r1) - 0.1] if seams else []
                edges = [(l0, l1), *((m, m) for m in marks), (r0, r1)]
                for i, ((p0, p1), (q0, q1)) in enumerate(zip(edges, edges[1:])):
                    e = 0.0010 * ((i + pair) % 2); n = int((p0 - shift) // 3.66) if marks else 0; su, sv = ju + 0.37 * n + 0.41 * i, jv + 0.23 * i; uv = lambda x, u: ((x / size[0] + su), (u / size[1] + sv)); ea, eb = lean(a) + e, lean(b) + e
                    sheet.face([F(p0, a, ea), F(q0, a, ea), F(q1, b, eb), F(p1, b, eb)], [uv(p0, a), uv(q0, a), uv(q1, b), uv(p1, b)], [F(p0, flat(a)), F(q0, flat(a)), F(q1, flat(b)), F(p1, flat(b))])
                    if abs(a - c0) < 1e-4:      # The narrow underside. From a distance it is thinner than a pixel, and dark dashes would crawl over the wall, so it takes the light of the wall. materials.ts darkens it close by
                        sheet.lit[len(sheet.f)] = (Vector(F(0, 0, 1)) - Vector(F(0, 0, 0))).normalized(); sheet.face([F(p0, a, 0), F(q0, a, 0), F(q0, a, ea), F(p0, a, ea)], [uv(p0, a - 0.017), uv(q0, a - 0.017), uv(q0, a), uv(p0, a)], [F(p0, flat(a) - THIN), F(q0, flat(a) - THIN), F(q0, flat(a)), F(p0, flat(a))])
    sheet.F = None


def shingles(sheet, region, exposure, thick, rnd, start=0.0, size=(2.288, 1.144)):
    """Courses of shingles up a slope, each lower edge lying on the course below."""
    F = sheet.F = region.F; n = math.ceil((region.high - start) / exposure)
    for k in range(math.floor((region.low - start) / exposure), n):
        c0 = start + k * exposure; row, su = rnd.randrange(8), rnd.random(); lift = lambda s: 0.002 + thick * (1 - (s - c0) / exposure); flat = lambda s: s + (k + 1) * THIN; uv = lambda x, s: (x / size[0] + su, (row + (s - c0) / exposure) / 8)
        for a, b, spans in region.rows(c0, c0 + exposure):
            for l0, l1, r0, r1 in spans:
                sheet.face([F(l0, a, lift(a)), F(r0, a, lift(a)), F(r1, b, lift(b)), F(l1, b, lift(b))], [uv(l0, a), uv(r0, a), uv(r1, b), uv(l1, b)], [F(l0, flat(a)), F(r0, flat(a)), F(r1, flat(b)), F(l1, flat(b))])
                if abs(a - c0) < 1e-4 or a <= region.low + 1e-4:
                    e = lift(a); dark = lambda x: (x / size[0] + su, (row + 0.004) / 8); sheet.face([F(l0, a, -0.004), F(r0, a, -0.004), F(r0, a, e), F(l0, a, e)], [dark(l0), dark(r0), dark(r0), dark(l0)], [F(l0, flat(a) - THIN), F(r0, flat(a) - THIN), F(r0, flat(a)), F(l0, flat(a))])
    sheet.F = None


BRICK = (0.204, 0.067)
def bricks(sheet, region, u0, u1, proud, size, move=(0, 0), bond=0.0, joint=0.006, deep=0.0075):
    """A wall of real bricks in running bond that match the picture on them. move: how many whole bricks and pairs of rows the picture is shifted. bond: moves the bond along the wall."""
    F = sheet.F = region.F; W, H = BRICK; ox, oy = move[0] * W, move[1] * 2 * H; P = lambda x, u, e: F(x, u, e); uv = lambda x, u: ((x + bond + ox) / size[0], (u + oy) / size[1])
    for r in range(math.floor(u0 / H), math.ceil(u1 / H)):
        lean = 0 if r % 2 else W / 2
        for a, b, spans in region.rows(max(u0, r * H), min(u1, (r + 1) * H)):
            for l0, l1, r0, r1 in spans:
                x = min(l0, l1); end = max(r0, r1); k = math.floor((x + bond - lean) / W)
                while k * W + lean - bond < end - 1e-4:
                    c0, c1 = k * W + lean - bond, (k + 1) * W + lean - bond; k += 1; p0, p1 = max(c0, x), min(c1, end)
                    if p1 - p0 < 0.004: continue
                    gl, gr, gb, gt = (joint if p0 == c0 else 0), (joint if p1 == c1 else 0), (joint if a <= r * H + 1e-4 else 0), (joint if b >= (r + 1) * H - 1e-4 else 0)
                    if p1 - p0 < gl + gr + 0.006 or b - a < gb + gt + 0.006:
                        sheet.face([P(p0, a, proud - deep), P(p1, a, proud - deep), P(p1, b, proud - deep), P(p0, b, proud - deep)], [uv(p0, a), uv(p1, a), uv(p1, b), uv(p0, b)], [P(p0, a, 0), P(p1, a, 0), P(p1, b, 0), P(p0, b, 0)]); continue
                    c = 0.0035; rings = []
                    for g, e in ((0, proud - deep), (1, proud - deep), (2, proud)):
                        d = [0 if not q else (0 if g == 0 else q if g == 1 else q + c) for q in (gl, gr, gb, gt)]; rings.append(((p0 + d[0], a + d[2]), (p1 - d[1], a + d[2]), (p1 - d[1], b - d[3]), (p0 + d[0], b - d[3]), e))
                    for q, w in zip(rings, rings[1:]):
                        for i in range(4):
                            j = (i + 1) % 4
                            if not (gb, gr, gt, gl)[i]: continue
                            pts = [(*q[i], q[4]), (*q[j], q[4]), (*w[j], w[4]), (*w[i], w[4])]; sheet.face([P(*p) for p in pts], [uv(p[0], p[1]) for p in pts], [P(p[0], p[1], 0) for p in pts])
                    q = rings[2]; sheet.face([P(*p, proud) for p in q[:4]], [uv(*p) for p in q[:4]], [P(*p, 0) for p in q[:4]])
    sheet.F = None


# ------------------------------------------------ the measured roofs, as pipeline/shell.py builds them
ROOFS = {r["id"]: r for r in json.loads((pathlib.Path(__file__).resolve().parents[2] / "house/house.json").read_text())["roofs"]}
OVER_EAVE, OVER_RAKE, SKY, DEEP = 0.32, 0.22, 0.05, -0.10      # how far a roof reaches past its wall, and where its top and underside lie beside the measured line


def slope(name, v, lift=0.0):
    """The height of a roof at a place along its axis. lift: SKY for the top of the boards, DEEP for the underside."""
    r = ROOFS[name]; a = r["axis"]; return r["eave"]["z"] + (r["ridge"]["z"] - r["eave"]["z"]) / (r["ridge"][a] - r["eave"][a]) * (v - r["eave"][a]) + lift


def reaches(name, z, lift=0.0):
    """Where along its axis a roof has a height."""
    r = ROOFS[name]; a = r["axis"]; return r["eave"][a] + (z - lift - r["eave"]["z"]) * (r["ridge"][a] - r["eave"][a]) / (r["ridge"]["z"] - r["eave"]["z"])
