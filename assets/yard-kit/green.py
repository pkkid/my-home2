"""Flowers, vegetables, and herbs for the yard, built leaf by leaf. Every point knows how the wind may move it: the attribute _SWAY holds
(bend 0..1: rooted to free, flutter 0..1: from the leaf's own base to its tip, phase: its own number), as in pipeline/grow.py."""
from kit import *
UP = Vector((0, 0, 1)); GOLD = 2.39996; TAU = 2 * math.pi


def curve_of(keys):
    """A smooth outline through (t, half width) pairs."""
    T, W = zip(*keys)
    def f(t):
        t = min(max(t, 0), 1); k = min(max(next((i for i in range(len(T) - 1) if t <= T[i + 1]), len(T) - 2), 0), len(T) - 2); h = T[k + 1] - T[k]; u = (t - T[k]) / h; d = lambda i: 0 if i in (0, len(T) - 1) else (W[i + 1] - W[i - 1]) / (T[i + 1] - T[i - 1])
        return max(0.0, (2 * u ** 3 - 3 * u ** 2 + 1) * W[k] + (u ** 3 - 2 * u ** 2 + u) * h * d(k) + (-2 * u ** 3 + 3 * u ** 2) * W[k + 1] + (u ** 3 - u ** 2) * h * d(k + 1))
    return f


OVAL = curve_of([(0, .10), (.10, .52), (.30, .94), (.50, 1), (.72, .84), (.90, .46), (.97, .18), (1, 0)]); SPOON = curve_of([(0, .06), (.15, .42), (.40, .86), (.62, 1), (.82, .80), (.94, .40), (1, 0)])
LANCE = curve_of([(0, .34), (.10, .70), (.30, 1), (.55, .82), (.80, .42), (.94, .12), (1, 0)]); STRAP = curve_of([(0, .55), (.15, .72), (.45, 1), (.75, .90), (.92, .45), (.98, .14), (1, 0)])
PETAL = curve_of([(0, .18), (.20, .50), (.50, .90), (.72, 1), (.88, .82), (.97, .42), (1, 0)]); FAN = curve_of([(0, .14), (.15, .30), (.40, .62), (.65, .95), (.80, 1), (.92, .80), (.98, .45), (1, 0)]); FACE = curve_of([(0, .20), (.18, .62), (.45, .98), (.62, 1), (.82, .80), (.95, .42), (1, 0)])
teeth = lambda f, n, k=.12: (lambda t: f(t) * (1 - k + k * abs(((t * n) % 1) * 2 - 1) ** .7) if t < .995 else 0)


class Plant:
    """One mesh with several materials: leaves, stalks, petals. root: where it leaves the soil, tall: the height at which it bends fully, give: how much of the full movement it gets."""
    def __init__(self, tall=0.3, give=1.0): self.V, self.F, self.T, self.K, self.S, self.mats = [], [], [], [], [], []; self.tall, self.give, self.zero, self.phase = tall, give, 0.0, 0.0

    def mat(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def put(self, p, flutter=0.0, own=0.0): self.V.append(Vector(p)); self.S.append((min(1.0, max(0.0, (p.z - self.zero) / self.tall)) ** 1.4 * self.give, flutter, (self.phase + own) % 1.0))

    def leaf(self, mat, at, forward, up, L, W, outline, seed, cells=(2, 2), cell=None, nx=1, ny=5, fold=0.2, droop=0.5, wave=0.0, ripples=3, thick=0.0004, twist=0.0, follow=False, curl=0.0, pinch=0.0, flutter=1.0, jag=0.0):
        """A blade with two faces. fold: how far its halves rise, droop: how far it bends down on its way (radians), wave: ruffles of the margin, curl: the margin turns down, pinch: skips the lowest part of the picture, jag: every other row is this much narrower, which makes teeth."""
        r = random.Random(seed); k = self.mat(mat); cell = seed % (cells[0] * cells[1]) if cell is None else cell; cx, cy = cell % cells[0], cell // cells[0]; f = Vector(forward).normalized(); s_ = f.cross(Vector(up)); s_ = s_.normalized() if s_.length > 1e-5 else f.orthogonal().normalized(); u = s_.cross(f); at = Vector(at)
        ph, own, lean = r.uniform(0, TAU), r.random(), r.uniform(-0.08, 0.08); y = z = an = prev = 0.0; rows, uvs, nrm = [], [], []; m = 2 * nx + 1
        for j in range(ny + 1):
            t = 1 - (1 - j / ny) ** 1.15; an += droop * (t - prev) * (0.6 + 0.8 * t); y += math.cos(an) * (t - prev) * L; z -= math.sin(an) * (t - prev) * L; prev = t; w = outline(t) * W / 2 * (1 - jag * (j % 2)); tw = twist * t; row, uv, nn = [], [], []
            for i in range(-nx, nx + 1):
                s = i / nx; a = abs(s); h = a ** 1.25 * w * fold - curl * W * a ** 3 * outline(t) + wave * W * math.sin(ripples * TAU * t + ph + (1.9 if s > 0 else 0)) * a ** 1.6 * min(1, 3 * t); x = s * w * (1 - 0.1 * abs(fold)); x, h = x * math.cos(tw) - h * math.sin(tw), x * math.sin(tw) + h * math.cos(tw)
                n = (s_ * (-s * fold - math.sin(tw)) + f * math.sin(an) + u * math.cos(an)).normalized(); row.append(at + s_ * (x + lean * L * t * t) + f * (y + h * math.sin(an)) + u * (z + h * math.cos(an))); nn.append(n)
                q = s if follow else s * outline(t); uv.append(((cx + 0.5 + q * 0.47) / cells[0], (cy + 0.02 + 0.96 * (pinch + t * (1 - pinch))) / cells[1]))
            rows.append(row); uvs.append(uv); nrm.append(nn)
        for sign in (1, -1):
            b = len(self.V)
            for j, (row, nn) in enumerate(zip(rows, nrm)):
                for i, (p, n) in enumerate(zip(row, nn)): self.put(p + n * (sign * thick / 2 * (0.15 if i in (0, m - 1) else 1)), flutter * (j / ny) ** 1.3, own)
            for j in range(ny):
                for i in range(m - 1):
                    q = [(j, i), (j, i + 1), (j + 1, nx)] if j == ny - 1 and outline(1) < 1e-4 else [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q if sign > 0 else q[::-1]; self.F.append([b + a * m + c for a, c in q]); self.T.append([uvs[a][c] for a, c in q]); self.K.append(k)
        return rows[-1][nx]

    def round_leaf(self, mat, at, up, R, seed, cells=(2, 1), rim=14, cup=0.26, lobes=7, notch=0.5, tip=(1, 0, 0), thick=0.0005):
        """A round leaf on its stalk, like a geranium's: scalloped rim, a notch at the back, slightly cupped and wavy."""
        r = random.Random(seed); k = self.mat(mat); cell = seed % (cells[0] * cells[1]); cx, cy = cell % cells[0], cell // cells[0]; u = Vector(up).normalized(); f = (Vector(tip) - u * Vector(tip).dot(u)).normalized(); s_ = f.cross(u); ph, own = r.uniform(0, TAU), r.random(); rings = [[(0.0, 0.0)]]
        for q in (0.5, 1.0): rings.append([(q, -math.pi + TAU * (i + 0.5) / rim) for i in range(rim)])
        def point(q, a):
            back = max(0.0, 1 - (math.pi - abs(a)) / 0.55); R_ = R * q * (1 - notch * back * q) * (1 + (0.055 * math.cos(lobes * a) + 0.03 * math.cos(2 * lobes * a)) * (q > 0.9)); h = R * (cup * q * q + 0.13 * q * q * math.sin(3 * a + ph) - 0.05 * math.sin(math.pi * q)); return at + f * R_ * math.cos(a) + s_ * R_ * math.sin(a) + u * h, (R_ * math.cos(a) / R, R_ * math.sin(a) / R)
        at = Vector(at)
        for sign in (1, -1):
            b = len(self.V); uv = []
            for ring in rings:
                for q, a in ring: p, t = point(q, a); self.put(p + u * (sign * thick / 2 * (0.15 if q > 0.9 else 1)), q * 0.8, own); uv.append(((cx + 0.5 + 0.44 * t[1]) / cells[0], (cy + 0.5 + 0.44 * t[0]) / cells[1]))
            fs = [(0, 1 + (i + 1) % rim, 1 + i) for i in range(rim)] + [(1 + i, 1 + (i + 1) % rim, 1 + rim + (i + 1) % rim, 1 + rim + i) for i in range(rim)]
            for q in fs:
                n = (self.V[b + q[1]] - self.V[b + q[0]]).cross(self.V[b + q[2]] - self.V[b + q[1]]); q = q if (n.dot(u) > 0) == (sign > 0) else q[::-1]; self.F.append([b + c for c in q]); self.T.append([uv[c] for c in q]); self.K.append(k)

    def stalk(self, points, r0, r1, mat="stem-green", sides=4, steps=5, line=False, picture=None, caps=True):
        """A round stalk along a bezier curve; returns its end and its direction there. line: use the points as they are. picture: (cells, cell), once along its length instead of in meters."""
        P = [Vector(p) for p in points]; k = self.mat(mat); size = material_spec(mat).get("size_m", [1, 1])
        def at(t):
            q = P
            while len(q) > 1: q = [a.lerp(b, t) for a, b in zip(q, q[1:])]
            return q[0]
        pts = P if line else [at(i / steps) for i in range(steps + 1)]; n = len(pts) - 1; b = len(self.V); x = None; S = 0.0; Q = []; R = (lambda t: r0(t)) if callable(r0) else (lambda t: r0 + (r1 - r0) * t)
        for j, p in enumerate(pts):
            d = (pts[min(j + 1, n)] - pts[max(j - 1, 0)]).normalized(); x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); S += (p - pts[j - 1]).length if j else 0; Q.append(S)
            for i in range(sides): self.put(p + (x * math.cos(TAU * i / sides) + y * math.sin(TAU * i / sides)) * R(j / n))
        def uv(i, j):
            if picture: (cx, cy), c = picture; return ((c % cx + 0.03 + 0.94 * i / sides) / cx, (c // cx + 0.01 + 0.98 * j / n) / cy)
            return (i / sides * TAU * R(0.0) / size[0], Q[j] / size[1])
        for j in range(n):
            for i in range(sides): i2 = (i + 1) % sides; self.F.append([b + j * sides + i, b + j * sides + i2, b + (j + 1) * sides + i2, b + (j + 1) * sides + i]); self.T.append([uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)]); self.K.append(k)
        if caps: self.F.append([b + n * sides + i for i in range(sides)]); self.T.append([uv(i, n) for i in range(sides)]); self.K.append(k)
        return pts[-1], (pts[-1] - pts[-2]).normalized()

    def bead(self, mat, at, way, profile, sides=6, whole=True, repeat=(1, 1)):
        """A small round body: hearts, buds, berries. profile: (height, radius) along `way`. The picture lies flat on it seen from above, or wraps around when repeat is given."""
        k = self.mat(mat); a = Vector(way).normalized(); x = a.orthogonal().normalized(); y = a.cross(x); b = len(self.V); at = Vector(at); n = len(profile); big = max(r for _, r in profile); h0, h1 = profile[0][0], profile[-1][0]
        for h, r in profile:
            for i in range(sides): self.put(at + a * h + (x * math.cos(TAU * i / sides) + y * math.sin(TAU * i / sides)) * r)
        def uv(i, j):
            h, r = profile[j]
            return (0.5 + 0.46 * r / big * math.cos(TAU * i / sides), 0.5 + 0.46 * r / big * math.sin(TAU * i / sides)) if whole else (i / sides * repeat[0], (h - h0) / (h1 - h0) * repeat[1])
        for j in range(n - 1):
            for i in range(sides): i2 = (i + 1) % sides; self.F.append([b + j * sides + i, b + j * sides + i2, b + (j + 1) * sides + i2, b + (j + 1) * sides + i]); self.T.append([uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)]); self.K.append(k)
        for j, back in ((0, True), (n - 1, False)):
            if profile[j][1] > 1e-5: q = [b + j * sides + i for i in range(sides)]; t = [uv(i, j) for i in range(sides)]; self.F.append(q[::-1] if back else q); self.T.append(t[::-1] if back else t); self.K.append(k)

    def done(self, name, role="dynamic", angle=75):
        me = bpy.data.meshes.new(name); me.from_pydata(self.V, [], self.F); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for T in self.T for t in T for c in t]); o = add(name, me, self.mats, role=role); me.polygons.foreach_set("material_index", self.K)
        s = me.attributes.new("_SWAY", "FLOAT_VECTOR", "POINT"); s.data.foreach_set("vector", [c for q in self.S for c in q]); smooth(o, angle); return o


def around(axis):
    a = Vector(axis).normalized(); x = a.orthogonal().normalized(); return a, x, a.cross(x)


# ------------------------------------------------------------------ flowers

def daisy(P, at, axis, R, seed, n=15, petals="petal-daisy-white", lod=1):
    a, x, y = around(axis); r = random.Random(seed); at = Vector(at); h = R * 0.30
    for i in range(n): w = (i + r.uniform(-.14, .14)) * TAU / n; o = x * math.cos(w) + y * math.sin(w); e = r.uniform(-.10, .20); P.leaf(petals, at + o * h * 0.7, o * math.cos(e) + a * math.sin(e), a, (R - h * 0.7) * r.uniform(.92, 1.05), R * 0.38, PETAL, seed * 31 + i, ny=3, fold=.10, droop=r.uniform(.1, .5), thick=.0003, flutter=.3)
    P.bead("daisy-heart-yellow", at - a * 0.0005, a, [(0, h * .9), (h * .22, h), (h * .50, h * .72), (h * .62, h * .25)], 8); P.bead("stem-green", at - a * R * .17, a, [(0, .0014), (R * .10, h * .8), (R * .15, h)], 6)


def pansy(P, at, axis, R, seed, yellow=False, up=UP):
    """Five petals: two behind, two at the sides, one below with the face."""
    a = Vector(axis).normalized(); u = (Vector(up) - a * Vector(up).dot(a)).normalized(); s = u.cross(a); r = random.Random(seed); at = Vector(at); c = 3 if yellow else 0
    for ang, cell, L, W, lift in ((-32, 0, 1.0, 1.15, -.0016), (30, 0, 1.0, 1.15, -.0011), (-98, 1, .92, 1.05, .0004), (97, 1, .92, 1.05, .0008), (180, 2, 1.0, 1.42, .0016)):
        w = math.radians(ang + r.uniform(-5, 5)); d = u * math.cos(w) + s * math.sin(w); P.leaf("petal-pansy", at + a * lift, d + a * .16, a, R * L * r.uniform(.95, 1.05), R * W, FACE, r.randrange(999), cells=(6, 1), cell=c + cell, nx=2, ny=5, fold=.05, droop=r.uniform(.15, .55), wave=.035, ripples=1.5, thick=.0003, follow=True, flutter=.4)
    P.bead("stem-green", at - a * R * .3, a, [(0, .0012), (R * .22, R * .16), (R * .27, R * .10)], 5)


def umbel(P, at, axis, R, seed, n=24, petals="petal-geranium"):
    """A geranium's round head of small five-petaled blossoms on short stalks, a few still in bud."""
    a, x, y = around(axis); r = random.Random(seed); at = Vector(at)
    for i in range(n):
        q = math.acos(1 - 1.55 * (i + .5) / n); w = i * GOLD + r.uniform(-.2, .2); d = (a * math.cos(q) + (x * math.cos(w) + y * math.sin(w)) * math.sin(q)).normalized(); p = at + d * R * r.uniform(.86, 1.04); P.stalk([at, at.lerp(p, .5) + a * R * .06, p], .0006, .0006, sides=3, steps=2, caps=False); b, bx, by = around(d + Vector((r.uniform(-.25, .25), r.uniform(-.25, .25), .1))); c = r.randrange(4)
        if i > n - 4: P.bead(petals, p, d, [(-.002, .0008), (.002, .0026), (.007, .0020), (.0095, .0004)], 5, False, (.2, .8)); continue
        rr = R * r.uniform(.36, .44)
        for m in range(5): v = m * TAU / 5 + i; o = bx * math.cos(v) + by * math.sin(v); P.leaf(petals, p + o * .0006, o + b * .22, b, rr, rr * .88, FAN, r.randrange(999), cells=(4, 1), cell=c, ny=2, fold=.12, droop=r.uniform(.2, .7), thick=.0003, flutter=.3)
    P.bead("stem-green", at, a, [(-.003, .0016), (0, .003), (.003, .0014)], 5)


def geranium(P, base, size, seed, heads=3, leaves=16, front=None, petals="petal-geranium"):
    r = random.Random(seed); base = Vector(base); P.phase = r.random()
    for i in range(leaves):
        t = (i + .5) / leaves; w = i * GOLD + r.uniform(-.2, .2); out = size * (.22 + .62 * t ** .6) * r.uniform(.85, 1.1); h = size * (.95 - .62 * t) * r.uniform(.85, 1.1); d = Vector((math.cos(w), math.sin(w), 0)); tip = base + d * out + UP * max(h, .02); P.stalk([base + d * .008, base + d * out * .35 + UP * h * .8, tip], .0016, .0011, steps=4)
        P.round_leaf("leaf-geranium", tip, UP + d * r.uniform(.35, 1.1) + Vector((r.uniform(-.35, .35), r.uniform(-.35, .35), 0)), size * r.uniform(.17, .27), r.randrange(999), tip=d)
    for i in range(heads):
        w = (i + r.uniform(-.2, .2)) * TAU / heads + seed; d = Vector((math.cos(w), math.sin(w), 0)) if front is None else (Vector((math.cos(w), math.sin(w), 0)) + Vector(front) * .7); tip = base + d * size * r.uniform(.22, .48) + UP * size * r.uniform(1.12, 1.45); e, q = P.stalk([base, base + d * size * .1 + UP * size * .7, tip], .0021, .0016, sides=5, steps=6); umbel(P, e, q + d * .3, size * r.uniform(.17, .21), r.randrange(999), r.choice((20, 24, 28)))


def daisies(P, base, size, seed, heads=8, leaves=40, front=None, R=.021):
    """Marguerites: a cushion of narrow cut leaves with white daisies above it."""
    r = random.Random(seed); base = Vector(base); P.phase = r.random()
    for i in range(leaves):
        t = (i + .5) / leaves; w = i * GOLD; q = math.acos(1 - .92 * t); d = Vector((math.cos(w) * math.sin(q), math.sin(w) * math.sin(q), math.cos(q))); L = size * r.uniform(.70, .95); e, v = P.stalk([base, base + d * L * .4 + UP * size * .10, base + d * L * .72 + UP * size * .05], .0010, .0007, sides=3, steps=3, caps=False)
        for k in range(5): c = (k - 2) * .55 + r.uniform(-.15, .15); s = v.cross(UP).normalized(); dd = v * math.cos(c) + s * math.sin(c) * 1.0; P.leaf("leaf-herb-fine", e - v * L * .06 * abs(k - 2), dd, UP + v * .2, L * r.uniform(.26, .38), L * .055, LANCE, r.randrange(999), ny=2, fold=.25, droop=r.uniform(.1, .7))
    for i in range(heads):
        w = i * GOLD + seed; q = .15 + .85 * ((i + .5) / heads) ** .6; d = Vector((math.cos(w) * math.sin(q), math.sin(w) * math.sin(q), math.cos(q))); d = d if front is None else (d + Vector(front) * .35).normalized(); tip = base + d * size * r.uniform(1.0, 1.25) + UP * size * .06; e, v = P.stalk([base, base + d * size * .5 + UP * size * .22, tip], .0011, .0009, sides=4, steps=5); daisy(P, e, v + UP * .5 + (Vector(front) * .7 if front else Vector()), R * r.uniform(.88, 1.12), r.randrange(999))


def pansies(P, base, size, seed, heads=4, leaves=18, front=None, yellow=None, R=.024):
    r = random.Random(seed); base = Vector(base); P.phase = r.random()
    for i in range(leaves): t = (i + .5) / leaves; w = i * GOLD; d = Vector((math.cos(w), math.sin(w), 0)); tip = base + d * size * (.12 + .55 * t) + UP * size * r.uniform(.25, .8) * (1.1 - .6 * t); P.stalk([base, base.lerp(tip, .5) + UP * size * .15, tip], .0009, .0008, sides=3, steps=3, caps=False); P.leaf("leaf-pansy", tip, d + UP * r.uniform(-.1, .5), UP + d * .3, size * r.uniform(.38, .52), size * r.uniform(.24, .32), teeth(OVAL, 5, .10), r.randrange(999), cells=(4, 1), ny=5, fold=.2, droop=r.uniform(.4, 1.0))
    for i in range(heads):
        w = i * TAU / heads + seed * .7 + r.uniform(-.3, .3); d = Vector((math.cos(w), math.sin(w), 0)); face = d + UP * .55 if front is None else Vector(front) + d * .55 + UP * .35; tip = base + d * size * r.uniform(.28, .55) + UP * size * r.uniform(.95, 1.25); e, _ = P.stalk([base, base + d * size * .1 + UP * size, tip - Vector(face).normalized() * R * .3], .0012, .0010, sides=4, steps=5); pansy(P, tip, face, R * r.uniform(.9, 1.1), r.randrange(999), (i + seed) % 2 == 1 if yellow is None else yellow)


def trailer(P, base, way, L, seed, wall=None, n=16, mat="leaf-pansy", size=.020, cells=(4, 1), over=.05):
    """A creeping stem that goes over a rim and hangs. way: outward. over: how far out the rim is."""
    r = random.Random(seed); base = Vector(base); d = Vector(way).normalized(); s = d.cross(UP); P.phase = r.random(); q = r.uniform(-.25, .25); z0, P.zero, tall = P.zero, base.z, P.tall; pts = [base, base + d * over * .5 + UP * .022, base + d * over + UP * .012 + s * q * L * .3, base + d * (over + .012) + s * q * L * .6 - UP * L * .4, base + d * (over + .010) + s * q * L * .8 - UP * L * .75, base + d * (over + .014) + s * q * L - UP * L]; line = spline(pts, 5); P.stalk(line, .0011, .0006, sides=3, line=True)
    for i in range(n):
        t = (i + 1.5) / (n + 1) * (len(line) - 1); k = min(int(t), len(line) - 2); p = line[k].lerp(line[k + 1], t - k); v = (line[k + 1] - line[k]).normalized(); w = i * GOLD; o = (s * math.cos(w) + d * abs(math.sin(w)) * .8 + v * .25).normalized(); e = p + o * size * .4; P.stalk([p, e], .0005, .0005, sides=3, line=True, caps=False); g = 1 - .45 * i / n; P.leaf(mat, e, o + v * .3, (d + UP * .8), size * g * r.uniform(.85, 1.15), size * .85 * g, OVAL, r.randrange(999), cells=cells, ny=3, fold=.2, droop=.4)
    P.zero = z0
