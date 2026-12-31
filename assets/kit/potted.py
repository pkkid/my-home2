"""Houseplants for the nook, built leaf by leaf: blades with two faces, stalks, fleshy leaves, pots, and one function per species."""
import math, random, sys
from bl.common import *
from tablekit import *
UP = Vector((0, 0, 1)); GOLD = 2.39996


def curve_of(keys):
    """A smooth outline through (t, half width) pairs."""
    T, W = zip(*keys)
    def f(t):
        k = min(max(next((i for i in range(len(T) - 1) if t <= T[i + 1]), len(T) - 2), 0), len(T) - 2); u = (t - T[k]) / (T[k + 1] - T[k]); d = lambda i: 0 if i in (0, len(T) - 1) else (W[i + 1] - W[i - 1]) / (T[i + 1] - T[i - 1]); h = T[k + 1] - T[k]
        return max(0.0, (2 * u ** 3 - 3 * u ** 2 + 1) * W[k] + (u ** 3 - 2 * u ** 2 + u) * h * d(k) + (-2 * u ** 3 + 3 * u ** 2) * W[k + 1] + (u ** 3 - u ** 2) * h * d(k + 1))
    return f


HEART = curve_of([(0, 0.74), (0.07, 0.93), (0.18, 1.0), (0.36, 0.93), (0.56, 0.69), (0.76, 0.38), (0.91, 0.12), (1, 0)])
OVAL = curve_of([(0, 0.10), (0.10, 0.52), (0.30, 0.94), (0.50, 1.0), (0.72, 0.84), (0.90, 0.46), (0.97, 0.18), (1, 0)])
SPOON = curve_of([(0, 0.06), (0.15, 0.42), (0.40, 0.86), (0.62, 1.0), (0.82, 0.80), (0.94, 0.40), (1, 0)])
LANCE = curve_of([(0, 0.34), (0.10, 0.70), (0.30, 1.0), (0.55, 0.82), (0.80, 0.42), (0.94, 0.12), (1, 0)])
PADDLE = curve_of([(0, 0.12), (0.06, 0.45), (0.20, 0.86), (0.42, 1.0), (0.66, 0.90), (0.86, 0.55), (0.96, 0.20), (1, 0)])
STRAP = curve_of([(0, 0.55), (0.15, 0.72), (0.45, 1.0), (0.75, 0.90), (0.92, 0.45), (0.98, 0.14), (1, 0)])


class Green:
    """Collects leaves or stalks of one material in one mesh."""
    def __init__(self): self.V, self.F, self.T, self.meters = [], [], [], False

    def leaf(self, at, forward, up, L, W, outline, seed, nx=2, ny=8, fold=0.2, droop=0.6, lobe=0.0, wave=0.0, ripples=3, thick=0.0005, follow=False, twist=0.0, start=0.0):
        """A blade from its stem to its tip. fold: how much its halves rise from the midrib, droop: how far it bends down, in radians. follow: the texture follows the margin."""
        r = random.Random(seed); cell = seed % 4; cx, cy = cell % 2, cell // 2; f = Vector(forward).normalized(); u = Vector(up); s_ = f.cross(u).normalized(); u = s_.cross(f); at = Vector(at); ph = r.uniform(0, 6.28); y = z = 0.0; an = start; prev = 0.0; rows = []; uvs = []; nrm = []; side = r.uniform(-0.10, 0.10)
        for j in range(ny + 1):
            t = 1 - (1 - j / ny) ** 1.15; an += droop * (t - prev) * (0.6 + 0.8 * t); y += math.cos(an) * (t - prev) * L; z -= math.sin(an) * (t - prev) * L; prev = t; w = outline(t) * W / 2; tw = twist * t; row = []; uv = []; nn = []
            for i in range(-nx, nx + 1):
                s = i / nx; a = abs(s); x = s * w; h = a ** 1.25 * w * fold + wave * W * math.sin(ripples * math.pi * t + ph + (1.6 if s > 0 else 0)) * a * a; back = lobe * L * math.sin(math.pi * 0.85 * a ** 0.9) * max(0.0, 1 - t / 0.40) ** 1.5; X, H = x * (1 - 0.1 * fold), h; X, H = X * math.cos(tw) - H * math.sin(tw), X * math.sin(tw) + H * math.cos(tw)
                n = Vector((-s * fold - math.sin(tw), math.sin(an), math.cos(an))).normalized(); p = Vector((X + side * L * t * t * 0.5, y - back * math.cos(an) + H * math.sin(an), z + back * math.sin(an) + H * math.cos(an))); row.append(at + s_ * p.x + f * p.y + u * p.z); nn.append((s_ * n.x + f * n.y + u * n.z).normalized())
                q = s if follow else s * outline(t); uv.append(((cx + 0.5 + q * 0.485) / 2, (cy + 0.015 + 0.97 * (t - back / L + lobe) / (1 + lobe)) / 2))
            rows.append(row); uvs.append(uv); nrm.append(nn)
        for sign in (1, -1):
            b = len(self.V); m = 2 * nx + 1
            for row, nn in zip(rows, nrm): self.V += [p + n * (sign * thick / 2 * (0.1 if i in (0, m - 1) else 1)) for i, (p, n) in enumerate(zip(row, nn))]
            for j in range(ny):
                for i in range(m - 1):
                    q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                    if j == ny - 1:                            # the tip is one point
                        if i != nx and i != nx - 1: q = [(j, i), (j, i + 1), (j + 1, nx)]
                        else: q = [(j, i), (j, i + 1), (j + 1, nx)]
                    q = q if sign > 0 else q[::-1]; self.F.append([b + a * m + c for a, c in q]); self.T.append([uvs[a][c] for a, c in q])

    def stalk(self, points, r0, r1, sides=5, steps=6, line=None):
        """A round stalk along a bezier curve; returns its end and its direction there. line: use these points as they are."""
        P = [Vector(p) for p in points]
        def at(t):
            q = P
            while len(q) > 1: q = [a.lerp(b, t) for a, b in zip(q, q[1:])]
            return q[0]
        pts = P if line else [at(i / steps) for i in range(steps + 1)]; n = len(pts) - 1; b = len(self.V); x = None; d = Vector((0, 0, 1)); s = 0.0; S = []
        for j, p in enumerate(pts):
            d = (pts[min(j + 1, n)] - pts[max(j - 1, 0)]).normalized(); x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); r = r0 + (r1 - r0) * j / n; s += (p - pts[j - 1]).length if j else 0; S.append(s); self.V += [p + (x * math.cos(a) + y * math.sin(a)) * r for a in (2 * math.pi * k / sides for k in range(sides))]
        turns = 2 * math.pi * r0; self.meters = True
        for j in range(n):
            for k in range(sides): k2 = (k + 1) % sides; self.F.append([b + j * sides + k, b + j * sides + k2, b + (j + 1) * sides + k2, b + (j + 1) * sides + k]); self.T.append([(k / sides * turns, S[j]), ((k + 1) / sides * turns, S[j]), ((k + 1) / sides * turns, S[j + 1]), (k / sides * turns, S[j + 1])])
        self.F.append([b + n * sides + k for k in range(sides)]); self.T.append([(r1 * math.cos(6.2832 * k / sides), S[-1] + r1 * math.sin(6.2832 * k / sides)) for k in range(sides)]); return pts[-1], (pts[-1] - pts[-2]).normalized()

    def fat(self, at, forward, up, L, W, H, outline, seed, ny=7, rim=8, bend=0.4, hollow=0.0):
        """A thick, juicy leaf, flat or hollow on top and round below. bend lifts its tip."""
        cell = seed % 4; f = Vector(forward).normalized(); s_ = f.cross(Vector(up)).normalized(); u = s_.cross(f); at = Vector(at); b = len(self.V); y = z = an = prev = 0.0; T = []
        for j in range(ny + 1):
            t = 1 - (1 - j / ny) ** 1.25; an += bend * (t - prev); y += math.cos(an) * (t - prev) * L; z += math.sin(an) * (t - prev) * L; prev = t; T.append(t); w = max(outline(t), 0.012) * W / 2; h = H * (0.25 + 0.75 * min(1, outline(t) * 1.1)) * max(0.05, 1 - t ** 7)
            for i in range(rim): a = i / rim * 2 * math.pi; c, s = math.cos(a), math.sin(a); hh = (0.30 - hollow * (1 - abs(c))) * h * s if s > 0 else 0.70 * h * s; p = Vector((c * w, y - math.sin(an) * hh, z + math.cos(an) * hh)); self.V.append(at + s_ * p.x + f * p.y + u * p.z)
        for j in range(ny):
            for i in range(rim):
                k = (i + 1) % rim; q = [(j, k), (j, i), (j + 1, i), (j + 1, k)]; self.F.append([b + a * rim + c for a, c in q]); self.T.append([((cell % 2 + 0.5 + 0.485 * math.cos(c / rim * 2 * math.pi)) / 2, (cell // 2 + 0.015 + 0.97 * T[a]) / 2) for a, c in q])
        self.F.append([b + ny * rim + i for i in range(rim)][::-1]); self.T.append([((cell % 2 + 0.5) / 2, (cell // 2 + 0.98) / 2)] * rim)

    def done(self, name, mat, role="dynamic", angle=80):
        me = bpy.data.meshes.new(name); me.from_pydata(self.V, [], self.F); uv = me.uv_layers.new(name="UVMap"); size = material_spec(mat).get("size_m", [1, 1]) if self.meters else (1, 1); flat = [(t[0] / size[0], t[1] / size[1]) for T in self.T for t in T]
        for l, t in zip(uv.data, flat): l.uv = t
        me.validate(); o = add(name, me, mat, role=role); smooth(o, angle); return o


# ------------------------------------------------------------------ pots

def soil(z, R, seed=1, dome=0.006, role="dynamic"):
    """Uneven potting soil, a little higher in the middle."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); n, m = 28, 7; off = Vector((seed * 3.1, seed * 1.7, 0)); rows = []
    for j in range(m + 1): t = j / m; rows.append([bm.verts.new((R * t * math.cos(a), R * t * math.sin(a), z + dome * (1 - t * t) + 0.0035 * noise.noise(Vector((R * t * math.cos(a) * 55, R * t * math.sin(a) * 55, 0)) + off) * (1 if j < m else 0.3))) for a in (2 * math.pi * i / n for i in range(n if j else 1))])
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new([a[0], b[i], b[(i + 1) % n]] if len(a) == 1 else [a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]])
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / 0.12, l.vert.co.y / 0.12)
    me = bpy.data.meshes.new("soil"); bm.to_mesh(me); bm.free(); o = add("soil", me, "soil-potting", role=role); smooth(o, 80); return o


def pot(mat, r0, r1, h, wall=0.005, lip=None, z=0.0, ripple=0, flutes=0, belly=0.0, segments=48, role="dynamic", inside=0.06):
    """A round pot, r0 wide at the bottom and r1 at the rim. lip: (height, how far it stands out). ripple: rings around it, flutes: grooves up its side, belly: bulge."""
    n = max(10, ripple * 4) if ripple or belly else 4; side = []
    for i in range(n + 1): t = i / n; side.append((r0 + (r1 - r0) * t + belly * math.sin(math.pi * t ** 0.85) + (0.0011 * math.cos(2 * math.pi * ripple * t) * min(1, 12 * t, 12 * (1 - t)) if ripple else 0), z + 0.004 + (h - 0.004) * t))
    prof = [(0, z), (r0 - 0.005, z), (r0 - 0.0012, z + 0.0012)] + side[:-1]
    if lip: prof += [(r1 - 0.0002 - (r1 - r0) * lip[0] / h, z + h - lip[0]), (r1 + lip[1], z + h - lip[0] + 0.001), (r1 + lip[1], z + h - 0.003)]; R = r1 + lip[1]
    else: R = r1; prof += [(r1, z + h - 0.0025)]
    prof += [(R - 0.0012, z + h - 0.0006), (R - wall * 0.5, z + h), (R - wall + 0.0008, z + h - 0.0008), (R - wall, z + h - 0.003), (R - wall - (r1 - r0) * inside / h, z + h - inside)]; o = turned("pot", prof, mat, segments=segments, angle=40, role=role)
    if flutes:
        for v in o.data.vertices:
            r = math.hypot(v.co.x, v.co.y); t = (v.co.z - z) / h
            if r > r0 * 0.98 and 0.02 < t < 0.97 and r > r0 + (r1 - r0) * t - 0.002: k = 1 - 0.010 * (0.5 + 0.5 * math.cos(flutes * math.atan2(v.co.y, v.co.x))); v.co.x *= k; v.co.y *= k
    return o


def saucer(mat, r, h=0.018, role="dynamic"): return turned("saucer", [(0, 0), (r * 0.80, 0), (r * 0.84, 0.0015), (r - 0.002, h - 0.002), (r, h), (r - 0.003, h + 0.0004), (r - 0.0048, h - 0.0015), (r * 0.80, 0.0055), (0, 0.0055)], mat, segments=48, angle=40, role=role)


# ------------------------------------------------------------------ species

def pothos(B, S, z, R, n, tall, size, seed, spread=1.0, low=0.15, back=None):
    """Epipremnum aureum in its bushy youth: long thin leaf stalks from the soil, heart-shaped blades that turn their faces up and out. Leaves keep clear of each other. back: a wall this far
    behind (+y) that the plant grows along."""
    r = random.Random(seed); done = []; near = 0.40
    while len(done) < n:
        k = len(done); a = k * GOLD + r.uniform(-0.6, 0.6); t = math.sqrt((k + 0.5) / n); el = 1 - t; reach = spread * (0.18 + 0.82 * t) * r.uniform(0.85, 1.1); h = tall * (low + (1 - low) * (1 - t ** 2.2)) * r.uniform(0.86, 1.06); L = size * r.uniform(0.72, 1.12) * (0.85 + 0.25 * t); out = Vector((math.cos(a), math.sin(a), 0)); tip = out * reach + UP * (z + h)
        if back: tip.y = min(tip.y, back - 0.030)
        if any((tip - q).length < near * (L + l) for q, l in done): near *= 0.985; continue
        near = 0.40
        foot = Vector((math.cos(a + 0.5), math.sin(a + 0.5), 0)) * R * 0.62 * math.sqrt(r.random()) + UP * (z - 0.004); mid = foot.lerp(tip, 0.45) + UP * h * 0.32 - out * reach * 0.10; end, d = S.stalk([foot, mid, tip], 0.0021, 0.0013, 5, 6); done.append((tip, L)); turn = r.uniform(-0.6, 0.6); f = Vector((math.cos(a + turn), math.sin(a + turn), -0.18 - 0.45 * t + r.uniform(-0.15, 0.2)))
        if back: f.normalize(); f.y = min(f.y, (back - 0.014 - tip.y) / L); b0 = len(B.V)
        B.leaf(end, f, UP + out * (0.55 * t + 0.1) + Vector((r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), 0)), L, L * r.uniform(0.78, 0.90), HEART, r.randrange(999), nx=3, ny=8, fold=r.uniform(0.10, 0.28), droop=r.uniform(0.35, 0.9), lobe=0.12, wave=0.012)
        if back:
            for v in B.V[b0:]: v.y = min(v.y, back - 0.004 + 0.1 * min(0.03, v.y - back))


def vine(B, S, path, size, seed, every=0.055, face=None, r0=0.0024):
    """A hanging pothos shoot through the given points, one leaf at every joint, alternating sides. face: the way the leaves look."""
    r = random.Random(seed); P = [Vector(p) for p in smooth_line(path, max(8, len(path) * 5))]; P = [p + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * 0.0035 for p in P]; S.stalk(P, r0, 0.0012, 5, line=True); run = 0.0; k = 0
    for a, b in zip(P, P[1:]):
        run += (b - a).length
        if run >= every:
            run = r.uniform(-0.012, 0.012); k += 1; d = (b - a).normalized(); F = (face(b) if face else Vector((b.x, b.y, 0))).normalized(); s = d.cross(F).normalized() * (1 if k % 2 else -1); L = size * r.uniform(0.70, 1.08) * (1 - 0.35 * k * every / max(0.3, sum((q - p).length for p, q in zip(P, P[1:])))); p = b + s * r.uniform(0.022, 0.034) + F * r.uniform(0.016, 0.030) + UP * r.uniform(0.004, 0.014); end, _ = S.stalk([b, b + s * 0.012 + F * 0.014 + UP * 0.012, p], 0.0013, 0.0010, 4, 3)
            B.leaf(end, s * r.uniform(0.25, 0.7) + F * r.uniform(0.15, 0.45) - UP * r.uniform(0.7, 1.1), F + UP * r.uniform(0.35, 0.8), L, L * r.uniform(0.78, 0.90), HEART, r.randrange(999), nx=3, ny=8, fold=r.uniform(0.12, 0.3), droop=r.uniform(0.1, 0.5), lobe=0.12, wave=0.012)


def zz(B, S, z, R, n, tall, seed):
    """Zamioculcas zamiifolia: stout upright stems, thick at the foot, with glossy leaflets in two ranks that point up along the stem."""
    r = random.Random(seed)
    for k in range(n):
        a = k * GOLD + r.uniform(-0.3, 0.3); t = math.sqrt((k + 0.5) / n); out = Vector((math.cos(a), math.sin(a), 0)); H = tall * (1.02 - 0.34 * t) * r.uniform(0.88, 1.04); foot = out * R * 0.55 * t + UP * (z - 0.005); lean = (0.05 + 0.52 * t) * H; pts = [foot, foot + UP * H * 0.45 + out * lean * 0.18, foot + UP * H * 0.80 + out * lean * 0.55, foot + UP * H + out * lean]; L = smooth_line(pts, 16); S.stalk(L, 0.0062, 0.0020, 7, line=True); plane = r.uniform(0, math.pi); m = r.randint(8, 10)
        for i in range(m):
            q = 0.26 + 0.72 * i / (m - 1); j = min(int(q * 16), 15); p = Vector(L[j]).lerp(Vector(L[j + 1]), q * 16 - j); d = (Vector(L[j + 1]) - Vector(L[j])).normalized(); x = d.cross(Vector((math.cos(plane), math.sin(plane), 0))).normalized(); fr = x.cross(d); l = (0.050 + 0.026 * math.sin(math.pi * min(1, q * 1.05))) * r.uniform(0.88, 1.08)
            for s in (-1, 1): sh = r.uniform(-0.004, 0.004); B.leaf(p + d * (sh + 0.006 * s), x * s * r.uniform(0.75, 0.95) + d * r.uniform(0.65, 0.95) + fr * r.uniform(-0.15, 0.2), fr + d * 0.1, l, l * 0.43, SPOON, r.randrange(999), nx=2, ny=4, fold=0.22, droop=r.uniform(-0.25, 0.25), thick=0.0010)
        e = Vector(L[-1]); d = (e - Vector(L[-2])).normalized(); B.leaf(e, d, d.orthogonal(), 0.050, 0.020, SPOON, k, nx=2, ny=6, fold=0.25, droop=0.2, thick=0.0010)


def tuft(B, at, axis, n, L, W, seed, droop=(0.6, 1.3), up=0.55, outline=LANCE, wave=0.0):
    """A head of narrow leaves around a stem tip."""
    r = random.Random(seed); axis = Vector(axis).normalized(); x = axis.orthogonal().normalized(); y = axis.cross(x)
    for i in range(n):
        a = i * GOLD + r.uniform(-0.2, 0.2); t = i / max(1, n - 1); o = x * math.cos(a) + y * math.sin(a); l = L * r.uniform(0.8, 1.1) * (1 - 0.35 * t); B.leaf(Vector(at) - axis * 0.022 * (1 - t) + o * 0.002, o * (1 - 0.65 * t) + axis * (up + 1.2 * t), axis - o * 0.2, l, W * r.uniform(0.85, 1.1), outline, r.randrange(999), nx=2, ny=9, fold=0.35, droop=r.uniform(*droop) * (1 - 0.4 * t), wave=wave)


def aloe(B, z, R, n, L, seed):
    """A tight rosette of stiff, pointed, spotted leaves, like the small aloe hybrids sold for windowsills."""
    r = random.Random(seed); tip = curve_of([(0, 0.92), (0.2, 1.0), (0.5, 0.78), (0.8, 0.36), (0.95, 0.09), (1, 0.02)])
    for k in range(n): t = k / (n - 1); a = k * GOLD + r.uniform(-0.12, 0.12); out = Vector((math.cos(a), math.sin(a), 0)); el = 0.42 + 1.02 * t ** 0.9; f = out * math.cos(el) + UP * math.sin(el); l = L * (1.0 - 0.42 * t) * r.uniform(0.9, 1.07); B.fat(out * R * 0.20 * (1 - t) + UP * (z + 0.004 + 0.020 * t), f, UP - out * 0.3, l, 0.030 * (1 - 0.35 * t), 0.0115 * (1 - 0.3 * t), tip, r.randrange(999), ny=7, rim=8, bend=r.uniform(0.25, 0.55), hollow=0.28)


def jade(B, S, z, R, seed, stems=5, tall=0.075):
    """Crassula ovata: short thick stems that fork, thick round leaves in crossed pairs near the ends."""
    r = random.Random(seed); egg = curve_of([(0, 0.20), (0.18, 0.60), (0.45, 0.96), (0.68, 1.0), (0.88, 0.70), (1, 0.12)])
    def shoot(p, d, l, rad, depth):
        q, e = S.stalk([p, p + d * l * 0.5 + UP * l * 0.06, p + d * l + UP * l * 0.12], rad, rad * 0.75, 7, 3)
        if depth and r.random() < 0.85:
            for s in (-1, 1): shoot(q, (e + e.orthogonal().normalized() * 0.55 * s + Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 0.25))).normalized(), l * 0.62, rad * 0.72, depth - 1)
            return
        x = e.orthogonal().normalized(); y = e.cross(x); m = 4
        for i in range(m):
            t = i / (m - 1); ax = (x if i % 2 else y); at = p.lerp(q, 0.45 + 0.52 * t) if i < m - 1 else q
            for s in (-1, 1): k = r.uniform(0.85, 1.1) * (1.0 - 0.45 * t); B.fat(at, ax * s * (1 - 0.35 * t) + e * (0.42 + 0.8 * t), e, 0.030 * k, 0.021 * k, 0.0075 * k, egg, r.randrange(999), ny=6, rim=8, bend=0.35)
    for k in range(stems): a = k * GOLD; out = Vector((math.cos(a), math.sin(a), 0)); t = k / stems; shoot(out * R * 0.45 * (0.2 + t) + UP * (z - 0.004), (UP + out * (0.15 + 0.75 * t)).normalized(), tall * r.uniform(0.7, 1.0) * (1 - 0.2 * t), 0.0050, 1)


def prayer(B, S, z, R, n, L, seed, tall=0.12):
    """Maranta leuconeura: low and spreading, oval leaves on thin stalks, held flat with light and dark herringbone."""
    r = random.Random(seed); done = []; tries = 0
    while len(done) < n and tries < 600:
        tries += 1; k = len(done); a = k * GOLD + r.uniform(-0.5, 0.5); t = math.sqrt((k + 0.4) / n); out = Vector((math.cos(a), math.sin(a), 0)); tip = out * (0.02 + 0.105 * t) + UP * (z + tall * (1.05 - 0.75 * t ** 1.6) * r.uniform(0.9, 1.08)); l = L * r.uniform(0.78, 1.08)
        if any((tip - q).length < 0.036 for q in done): continue
        done.append(tip); foot = out * R * 0.5 * t + UP * (z - 0.003); end, d = S.stalk([foot, foot.lerp(tip, 0.4) + UP * tall * 0.35, tip], 0.0017, 0.0011, 5, 5); B.leaf(end, out + Vector((r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), 0.30 - 0.75 * t)), UP + out * 0.35, l, l * r.uniform(0.56, 0.64), OVAL, r.randrange(999), nx=3, ny=8, fold=r.uniform(0.10, 0.22), droop=r.uniform(0.35, 0.9), wave=0.018, ripples=4)
