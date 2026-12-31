"""The roofs: courses of shingles, ridge caps, boards and gutters at the edges, soffits, flashing, and the porch with its columns."""
from outkit import *
from outwalls import OUT, SHUTTER, TRIM, board, casing
from bl.house import HOUSE, faces, sweep

DARK, BROWN, SOFFIT, METAL = "shingle-architectural-charcoal", "shingle-architectural-brown", "soffit-vinyl-vented", "metal-aluminum-satin"
STEP, THICK, S = 0.143, 0.0075, (0.512, 0.512)


class Slope:
    """One side of a roof. eave: a point on its lower edge. down: the level way the water runs. rise: up per meter level."""
    def __init__(self, eave, down, rise):
        c = 1 / math.hypot(1, rise); d = Vector((*down, 0)); u = -d * c + Vector((0, 0, rise * c)); n = d * rise * c + Vector((0, 0, c)); self.F = Frame(eave, u.cross(n), u); self.rise, self.c, self.n = rise, c, n


def slab(s, F, a0, a1, u0, u1, e0, e1, c=0.003, skip=""): s.block((a0, u0, e0), (a1, u1, e1), lambda p: F(p.x, p.y, p.z), chamfer=c, skip=skip, size=S)


def build():
    R = faces("roof", ""); rnd = random.Random(11); dark, brown, white, soft, tin = Sheet(), Sheet(), Sheet(), Sheet(), Sheet()
    # name: a point on the lower edge (top of the measured slab), the way down, rise, sheet, how long it is, (left rake, right rake) as places along the eave seen from outside
    front, rear, long_, shed = (0.0, -1.0), (0.0, 1.0), (0.0, 1.0), (0.0, 1.0)
    P = {}
    def slope(name, at, down, rise, sheet, more=(), start=-0.03):
        L = P[name] = Slope(at, down, rise); t = coplanar(R, tuple(L.n), L.n.dot(Vector(at)), 0.02); g = Region(t, L.F, more=[[(a0, u0), (a1, u0), (a1, u1), (a0, u1)] for a0, a1, u0, u1 in more]); shingles(sheet, g, STEP, THICK, rnd, start=start); L.top = g.high; return L
    m = 0.036                                                        # how far shingles reach past the boards
    sf = (6.45 - 5.11) / (2.81 + 1.02); lf = math.hypot(3.83, 1.34); slope("front", (0, -1.02, 5.11), front, sf, dark, [(-5.75 - m, 6.95 + m, -m, 0.02), (-5.75 - m, -5.74, -m, lf), (6.94, 6.95 + m, -m, lf)])
    sr = (6.45 - 5.08) / (6.95 - 2.81); lr = math.hypot(4.14, 1.37); below = math.hypot(0.8, 0.265); sr2 = sr
    slope("right", (0, 6.95, 5.08), rear, sr, dark, [(-5.2, -0.1 + 0.0, -m, 0.02), (-6.95 - m, -6.94, -below - m, lr), (-6.95 - m, -5.2 + m, -below - m, -below + 0.02), (-5.21, -5.2 + m, -below - m, 0.0)], start=-0.03 - 6 * STEP)
    sl = (6.45 - 3.41) / (11.85 - 2.81); ll = math.hypot(9.04, 3.04); y345 = math.hypot(11.85 - 6.95, (11.85 - 6.95) * sl)
    slope("long", (0, 11.85, 3.41), rear, sl, dark, [(-0.4 - m, 5.75 + m, -m, 0.02), (5.74, 5.75 + m, -m, ll), (-0.4 - m, -0.39, -m, y345 - 0.02)])
    ss = (4.032 - 2.5) / (10.9 - 6.2); ls = math.hypot(4.7, 1.532); slope("shed", (0, 10.9, 2.5), rear, ss, dark, [(-6.95 - m, -0.87, -m, 0.02), (-6.95 - m, -6.94, -m, ls)])
    sg = (3.63 - 2.48) / 3.53; lg = math.hypot(3.53, 1.15); sb = (3.63 - 2.48) / 3.57; lb = math.hypot(3.57, 1.15)
    slope("garage-front", (0, -0.4, 2.48), front, sg, brown, [(-8.3 - m, -5.575, -m, 0.02), (-8.3 - m, -8.29, -m, lg)]); slope("garage-back", (0, 6.7, 2.48), rear, sb, brown, [(5.575, 8.3 + m, -m, 0.02), (8.29, 8.3 + m, -m, lb)])
    na, nb = (4.63 - 2.45) / 2.35, (4.63 - 2.44) / 2.3; la, lb_ = math.hypot(2.35, 2.18), math.hypot(2.3, 2.19)
    slope("nook-front", (0, 2.9, 2.45), front, na, dark, [(6.756, 9.55 + m, -m, 0.02), (9.54, 9.55 + m, -m, la)]); slope("nook-back", (0, 7.55, 2.44), rear, nb, dark, [(-9.55 - m, -6.756, -m, 0.02), (-9.55 - m, -9.54, -m, lb_)])
    sp = (3.2 - 2.59) / 2; lp = math.hypot(2, 0.61)
    slope("porch-left", (-2, 0, 2.59), (-1, 0), sp, dark, [(0.665, 1.95 + m, -m, 0.02), (1.94, 1.95 + m, -m, lp)]); slope("porch-right", (2, 0, 2.59), (1, 0), sp, dark, [(-1.95 - m, -0.665, -m, 0.02), (-1.95 - m, -1.94, -m, lp)])

    # ridge caps: one short bent shingle after the other, all lying the same way
    def ridge(sheet, a, b, A, B, w=0.15):
        a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; n = round(L / STEP); st = L / n; side = [(-P[A].F.u, P[A].n), (-P[B].F.u, P[B].n)]
        for i in range(n):
            p, q = a + d * i * st, a + d * (i + 1) * st; row, ju = rnd.randrange(8), rnd.random(); h0, h1 = 0.018, 0.009
            for k, (o, nn) in enumerate(side):
                up = Vector((0, 0, 1)); pts = [p + up * (h0 + 0.004), q + up * (h1 + 0.004), q + o * w + nn * h1, p + o * w + nn * h0]; uv = [(ju, row / 8 + 0.004), (ju, row / 8 + 0.12), (ju + w / 2.288, row / 8 + 0.12), (ju + w / 2.288, row / 8 + 0.004)]
                want = (nn); f = (pts[1] - pts[0]).cross(pts[2] - pts[1]).dot(want) > 0; sheet.face(pts if f else pts[::-1], uv if f else uv[::-1])
                for e in ([p + up * (h0 + 0.004), p + up * h1, p + o * w + nn * 0.004, p + o * w + nn * h0], [p + o * w + nn * h0, q + o * w + nn * h1, q + o * w - nn * 0.003, p + o * w - nn * 0.003]):
                    g = (e[1] - e[0]).cross(e[2] - e[1]); f = g.dot(-d if e[0] == pts[0] else o) > 0; sheet.face(e if f else e[::-1], [(ju, row / 8 + 0.003)] * 4)
    ridge(dark, (-5.75 - m, 2.81, 6.45), (6.95 + m, 2.81, 6.45), "front", "right"); ridge(brown, (-8.3 - m, 3.13, 3.63), (-5.58, 3.13, 3.63), "garage-front", "garage-back"); ridge(dark, (9.55 + m, 5.25, 4.63), (6.76, 5.25, 4.63), "nook-front", "nook-back"); ridge(dark, (0, -1.95 - m, 3.2), (0, -0.67, 3.2), "porch-left", "porch-right")

    # boards at the lower edges, with a thin metal drip edge that shows as a white line below the shingles
    def eave(name, a0, a1, h, drop=0.0):
        L = P[name]; F0 = L.F; d = -Vector((F0.u.x, F0.u.y, 0)).normalized(); at = F0.at + F0.u * drop; F = Frame(at, F0.a, (0, 0, 1)); board(white, F, a0, a1, -h, 0.004, out=0.022, skip="", base=-0.004); board(white, F, a0 - 0.004, a1 + 0.004, -0.012, 0.0015, out=0.031, c=0.0015); return F, h
    def rake(name, x, out, u0, u1, h=0.15, second=0.0):
        """The sloping boards of a gable. out: 1 where the outside is toward larger places along the eave, else -1."""
        F = P[name].F; q = sorted((x, x + out * 0.022)); slab(white, F, q[0], q[1], u0, u1, -h, 0.0); q = sorted((x - out * 0.01, x + out * 0.030)); slab(white, F, q[0], q[1], u0, u1, -0.004, 0.0015, c=0.001)
        if second: q = sorted((x, x + out * 0.034)); slab(white, F, q[0], q[1], u0, u1, -second, 0.0)
    def soffit(x0, x1, y0, y1, z, vented=True, along="x"):
        n = 0.3048 if vented else S[0]; (soft if vented else white).face([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], [((p[0], p[1])[:: 1 if along == "x" else -1][0] / n, (p[0], p[1])[:: 1 if along == "x" else -1][1] / n) for p in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))])
    def flap(pts, n):                                               # a flat white face that closes the end of an eave
        v = [Vector(p) for p in pts]; f = (v[1] - v[0]).cross(v[2] - v[1]).dot(Vector(n)) > 0; v = v if f else v[::-1]; k = 0 if abs(n[1]) else 1; white.face(v, [(p[k] / S[0], p[2] / S[1]) for p in v])
    e = 0.022
    eave("front", -5.75 - e, 6.95 + e, 0.20); soffit(-5.75, 6.95, -1.03, -0.66, 4.912)
    eave("right", -5.2, -0.1, 0.20); soffit(0.12, 5.36, 6.33, 6.96, 4.882); eave("right", -6.95 - e, -5.2 + e, 0.20, -below); [soffit(*q, 4.617) for q in ((5.2, 5.36, 6.34, 7.76), (6.75, 6.95, 6.34, 7.76), (5.36, 6.75, 7.26, 7.76))]      # around the shower, not through it
    eave("long", -0.4 - e, 5.75 + e, 0.20); soffit(-5.75, 0.4, 11.24, 11.86, 3.212); eave("shed", -6.95 - e, -0.872, 0.19); soffit(0.86, 6.95, 10.54, 10.91, 2.312)
    eave("garage-front", -8.3 - e, -5.576, 0.15); soffit(-8.3, -5.56, -0.41, -0.08, 2.332); eave("garage-back", 5.576, 8.3 + e, 0.15); soffit(-8.3, -5.57, 6.34, 6.71, 2.332)
    eave("nook-front", 6.77, 9.55 + e, 0.17); soffit(6.75, 9.55, 2.89, 3.26, 2.282); eave("nook-back", -9.55 - e, -6.77, 0.17); soffit(6.75, 9.55, 7.21, 7.56, 2.272)
    soffit(-5.575, 6.756, -0.68, -0.08, 2.372)                       # under the overhang of the upper floor
    # gable edges, each with the board behind it that covers the underside
    for name, x, o, u0, u1, h, w in (("front", -5.75, -1, 0, lf, 0.15, 0.175), ("front", 6.95, 1, 0, lf, 0.15, 0.194), ("right", -6.95, -1, -below, lr, 0.15, 0.194), ("long", 5.75, 1, 0, ll, 0.15, 0.175), ("long", -0.4, -1, 0, y345, 0.15, 0.125), ("right", -5.2, 1, -below, 0.0, 0.15, 0.155),
                                     ("shed", -6.95, -1, 0, ls - 0.3, 0.15, 0.194), ("garage-front", -8.3, -1, 0, lg, 0.13, 0.198), ("garage-back", 8.3, 1, 0, lb, 0.13, 0.198), ("nook-front", 9.55, 1, 0, la, 0.16, 0.14), ("nook-back", -9.55, -1, 0, lb_, 0.16, 0.14)):
        rake(name, x, o, u0 - 0.02, u1 + 0.012, h, 0.055 if h > 0.13 else 0); q = sorted((x, x - o * (w + 0.01))); slab(white, P[name].F, q[0], q[1], u0, u1, -0.137, -0.127, c=0, skip="xXyYZ")
        F = P[name].F; q = sorted((x - o * w, x - o * (w - 0.022))); slab(white, F, q[0], q[1], u0 + 0.05, u1, -0.235, -0.11, c=0.002, skip="Z")      # the frieze where siding meets the gable
    # the eave box closed at its ends
    for x, y0, y1, zt, rise, h, o in ((-5.75 - e, -1.04, -0.60, 5.11, sf, 0.20, -1), (6.95 + e, -1.04, -0.60, 5.11, sf, 0.20, 1), (6.95 + e, 7.77, 7.22, 4.815, sr, 0.20, 1), (5.2 - e, 7.77, 7.0, 4.815, sr, 0.20, -1), (-5.75 - e, 11.87, 11.2, 3.41, sl, 0.20, -1), (0.4 + e, 11.87, 11.2, 3.41, sl, 0.20, 1), (6.95 + e, 10.92, 10.5, 2.5, ss, 0.19, 1),
                                 (-8.3 - e, -0.42, -0.04, 2.48, sg, 0.15, -1), (-8.3 - e, 6.72, 6.3, 2.48, sb, 0.15, -1), (9.55 + e, 2.88, 3.28, 2.45, na, 0.17, 1), (9.55 + e, 7.57, 7.19, 2.44, nb, 0.17, 1)):
        up = abs(y1 - y0) * rise; b = zt - h; flap([(x, y0, zt - 0.01), (x, y0, b), (x, y1, b), (x, y1, zt - 0.02 + up)], (o, 0, 0)); xi = x - o * (0.215 if abs(x) < 8 or x < 0 else 0.16); flap([(x, y1, b), (xi, y1, b), (xi, y1, b + up), (x, y1, b + up)], (0, 1 if y1 > y0 else -1, 0)); q = [Vector(p) for p in ((x, y0, b + 0.001), (xi, y0, b + 0.001), (xi, y1, b + 0.001), (x, y1, b + 0.001))]; q = q if (q[1] - q[0]).cross(q[2] - q[1]).z < 0 else q[::-1]; white.face(q, [(p.x / S[0], p.y / S[1]) for p in q])

    # ------------------------------------------------ flashing: thin bent metal where roofs meet walls and the chimney
    def flash(p, q, up, out):
        p, q, up, out = Vector(p), Vector(q), Vector(up), Vector(out); f = lambda a, b, c, d, n: tin.face([a, b, c, d] if (b - a).cross(c - b).dot(n) > 0 else [d, c, b, a], [(0, 0), (1, 0), (1, 0.5), (0, 0.5)]); f(p, q, q + up, p + up, out); f(p, q, q + out, p + out, up)
    z = lambda name, y: P[name].F.at.z + abs(P[name].F.at.y - y) * P[name].rise + 0.013
    ch = HOUSE["chimney"]; (cx0, cx1), cy = ch["x"], ch["y"][0] - 0.1
    flash((cx0 - 0.02, cy - 0.024, z("shed", cy - 0.02)), (cx1 + 0.02, cy - 0.024, z("shed", cy - 0.02)), (0, 0, 0.09), (0, -0.09, 0.03))
    n = 4
    for i in range(n): ya, yb = cy - 0.02 + (10.9 - cy) * i / n, cy + (10.9 - cy) * (i + 1) / n; flash((cx1 + 0.024, ya, z("shed", ya)), (cx1 + 0.024, yb, z("shed", yb)), (0, 0, 0.10), (0.07, 0, 0))
    flash((0.42, 6.366, z("shed", 6.366)), (5.35, 6.366, z("shed", 6.366)), (0, 0, 0.055), (0, 0.055, -0.018)); flash((5.33, 6.37, z("shed", 6.37)), (5.33, 7.27, z("shed", 7.27)), (0, 0, 0.055), (-0.05, 0, 0)); flash((5.33, 7.29, z("shed", 7.29)), (6.78, 7.29, z("shed", 7.29)), (0, 0, 0.055), (0, 0.055, -0.018))
    flash((0.30, 6.37, z("shed", 6.37)), (0.30, 10.40, z("shed", 10.40)), (0, 0, 0.055), (0.05, 0, 0))
    for nm, y0, y1 in (("nook-front", 2.92, 5.24), ("nook-back", 7.53, 5.26)): flash((6.78, y0, z(nm, y0) + 0.004), (6.78, y1, z(nm, y1) + 0.004), (0, 0, 0.055), (0.05, 0, 0))
    for nm, y0, y1 in (("garage-front", -0.38, 3.12), ("garage-back", 6.68, 3.14)): flash((-5.60, y0, z(nm, y0)), (-5.60, y1, z(nm, y1)), (0, 0, 0.055), (-0.05, 0, 0))
    for sx in (-1, 1): flash((sx * 1.98, -0.69, 2.59 + 0.02 * sp + 0.013), (0, -0.69, 3.2 + 0.013), (0, 0, 0.055), (0, -0.05, 0))
    for nm, sk in (("nook-back", "nook-skylight"), ("right", "primary-bath-skylight")):       # a metal apron around each skylight
        L = P[nm]; o = next((q for q in HOUSE.get("skylights", []) if q["id"] == sk), None); x, y = (o["x"], o["y"]) if o else (((7.28, 8.47), (5.88, 6.87)) if nm == "nook-back" else ((5.57, 6.14), (4.9, 5.75))); u = sorted(L.F.back((0, v, L.F.at.z + abs(L.F.at.y - v) * L.rise))[1] for v in y); a0, a1 = -x[1], -x[0]; w = 0.07
        for r in ((a0 - w, a0, u[0] - w, u[1] + w), (a1, a1 + w, u[0] - w, u[1] + w), (a0, a1, u[0] - w, u[0]), (a0, a1, u[1], u[1] + w)): slab(tin, L.F, *r[:2], *r[2:], -0.01, 0.013, c=0.002, skip="z")

    # ------------------------------------------------ gutters and downspouts
    K = [(0.0, 0.0), (0.0, -0.105), (0.085, -0.105), (0.094, -0.070), (0.110, -0.045), (0.122, -0.022), (0.124, 0.0), (0.114, 0.0), (0.114, -0.010), (0.112, -0.024), (0.084, -0.060), (0.076, -0.099), (0.006, -0.099), (0.006, 0.0)]
    pipes = []
    for path in ([(-5.59, -0.425, 2.462), (-8.34, -0.425, 2.462)], [(9.59, 2.875, 2.432), (6.785, 2.875, 2.432)], [(6.785, 7.575, 2.422), (9.59, 7.575, 2.422)]):
        p = path if (Vector(path[1]) - Vector(path[0])).x * (path[0][1] - 5) > 0 else path[::-1]; g = sweep("gutter", K, p, TRIM, **OUT); pipes.append(g)
    def spout(pts):
        pts = [Vector(p) for p in pts]
        for i, (a, b) in enumerate(zip(pts, pts[1:])): d = (b - a).normalized() * 0.016; pipe(white, a - (d if i else d * 0), b + (d if i < len(pts) - 2 else d * 0))      # the pieces of a bend overlap
    def pipe(s, a, b, w=0.075, d=0.055):                            # a square pipe with ribs pressed into it
        a, b = Vector(a), Vector(b); L = (b - a).length; z_ = (b - a) / L; x = Vector((1, 0, 0)) if abs(z_.x) < 0.9 else Vector((0, 1, 0)); y = z_.cross(x).normalized(); x = y.cross(z_); prof = []; k = 0.006
        for sx, sy, ax in ((-1, -1, 0), (1, -1, 1), (1, 1, 0), (-1, 1, 1)):
            h, t = (w / 2, d / 2) if not ax else (d / 2, w / 2); m_ = 2
            for i in range(m_ * 4): v = -1 + 2 * i / (m_ * 4); q = v * h; r = t - (0.004 if i % 4 in (2, 3) and 0 < i else 0); prof.append({(-1, -1): (q, -r), (1, -1): (r, q), (1, 1): (-q, r), (-1, 1): (-r, -q)}[(sx, sy)])
        n = len(prof); run = [i * 0.012 for i in range(n + 1)]
        for i in range(n): j = (i + 1) % n; p, q = prof[i], prof[j]; s.face([a + x * p[0] + y * p[1], a + x * q[0] + y * q[1], b + x * q[0] + y * q[1], b + x * p[0] + y * p[1]], [(run[i] / S[0], 0), (run[i + 1] / S[0], 0), (run[i + 1] / S[0], L / S[1]), (run[i] / S[0], L / S[1])])
    spout([(-8.24, -0.49, 2.38), (-8.24, -0.47, 2.27), (-8.202, -0.07, 2.10), (-8.202, -0.05, 2.02), (-8.202, -0.05, -0.02), (-8.24, -0.07, -0.12), (-8.42, -0.14, -0.17)])
    spout([(9.47, 2.80, 2.34), (9.47, 2.82, 2.24), (9.455, 3.17, 2.08), (9.455, 3.19, 2.0), (9.455, 3.19, -0.22), (9.47, 3.10, -0.31), (9.50, 2.90, -0.35)]); spout([(9.47, 7.65, 2.33), (9.47, 7.63, 2.23), (9.455, 7.30, 2.07), (9.455, 7.28, 1.99), (9.455, 7.28, 0.06), (9.50, 7.34, 0.0), (9.62, 7.42, -0.02)])

    # ------------------------------------------------ porch
    n = P["porch-left"].F; ribs = Sheet()
    for nm in ("porch-left", "porch-right"):                         # planks run from the front to the house
        F = P[nm].F; W = 0.15; k0, k1 = 0.56 / 1.0, lp - 0.004; a = (0.655, 1.93) if nm == "porch-left" else (-1.93, -0.655); u = k0
        while u < k1 - 0.01:
            v = min(u + W, k1); d = -0.138
            for (p, x), (q, y) in zip(((u, d + 0.005), (u + 0.004, d + 0.005), (u + 0.009, d), (v - 0.0005, d)), ((u + 0.004, d + 0.005), (u + 0.009, d), (v - 0.0005, d), (v, d + 0.005))): ribs.face([F(a[0], p, x), F(a[0], q, y), F(a[1], q, y), F(a[1], p, x)], [(a[0] / 0.5, p / 0.5), (a[0] / 0.5, q / 0.5), (a[1] / 0.5, q / 0.5), (a[1] / 0.5, p / 0.5)])
            u = v
    for sx in (-1, 1):
        nm, o = ("porch-left", 1) if sx < 0 else ("porch-right", -1); F = P[nm].F; x = (1.95 if sx < 0 else -1.95); q = sorted((x, x + o * 0.022)); slab(white, F, q[0], q[1], -0.02, lp + 0.007, -0.155, 0.0); q = sorted((x, x + o * 0.034)); slab(white, F, q[0], q[1], -0.02, lp + 0.007, -0.05, 0.0)
        q = sorted((x, x - o * 0.09)); slab(white, F, q[0], q[1], 0.35, lp + 0.007, -0.155, -0.11, c=0.002, skip="Z")
        eave(nm, *sorted((x + o * e, 0.665 * (1 if sx < 0 else -1))), 0.205)
        lo, hi = sorted((sx * 1.4, sx * 1.6)); white.block((lo, -1.85, 2.38), (hi, -0.655, 2.70), chamfer=0.004, skip="YZ", size=S); lo, hi = sorted((sx * 1.6, sx * 2.0)); white.face([(lo, -0.66, 2.385), (hi, -0.66, 2.385), (hi, -1.96, 2.385), (lo, -1.96, 2.385)], [(0, 0), (1, 0), (1, 3), (0, 3)])
        flap([(sx * 1.4, -1.955, 2.385), (sx * 2.018, -1.955, 2.385), (sx * 2.018, -1.955, 2.58), (sx * 1.4, -1.955, 2.70)], (0, -1, 0)); white.face([(sx * a, b, 2.3851) for a, b in ((1.4, -1.955), (1.4, -1.85), (1.6, -1.85), (1.6, -1.955))][:: 1 if sx > 0 else -1], [(0, 0), (0, 0.2), (0.4, 0.2), (0.4, 0)])
        flap([(sx * 1.4, -1.955, 2.385), (sx * 1.4, -1.84, 2.385), (sx * 1.4, -1.84, 2.72), (sx * 1.4, -1.955, 2.70)], (-sx, 0, 0))
        column(sx * 1.5, -1.65, -0.2, 2.38)
    ribs.make("porch-ceiling", TRIM, **OUT)

    cap(ch)
    dark.make("roof", DARK, flat=True, density=0.5, **OUT); brown.make("roof-garage", BROWN, flat=True, density=0.5, **OUT); white.make("trim-roof", TRIM, density=0.8, **OUT); soft.make("soffits", SOFFIT, density=0.8, **OUT); tin.make("flashing", METAL, role="dynamic")
    return P


def column(x, y, z0, z1, r=0.113, n=18):
    """Round, with shallow flutes that end below the rings, on a square block."""
    s = Sheet(); s.block((x - 0.15, y - 0.15, z0), (x + 0.15, y + 0.15, z0 + 0.05), chamfer=0.004, skip="z", size=S); m = n * 6; T = 2 * math.pi
    def ring(rad, z, cut=0.0): return [(x + (q := rad - cut * max(0.0, math.sin(math.pi * ((i % 6) - 1) / 4) if 1 <= i % 6 <= 5 else 0)) * math.cos(T * i / m), y + q * math.sin(T * i / m), z) for i in range(m)]
    g = 0.009; levels = [(r + 0.030, z0 + 0.05, 0), (r + 0.036, z0 + 0.062, 0), (r + 0.036, z0 + 0.078, 0), (r + 0.028, z0 + 0.09, 0), (r + 0.012, z0 + 0.10, 0), (r + 0.002, z0 + 0.115, 0), (r, z0 + 0.15, 0), (r, z0 + 0.165, g), (r * 0.93, z1 - 0.17, g), (r * 0.93, z1 - 0.155, 0), (r * 0.93, z1 - 0.12, 0), (r + 0.008, z1 - 0.115, 0), (r + 0.010, z1 - 0.105, 0), (r + 0.002, z1 - 0.095, 0), (r - 0.004, z1 - 0.06, 0), (r + 0.012, z1 - 0.045, 0), (r + 0.020, z1 - 0.030, 0)]; R = [ring(*q) for q in levels]; v = []; f = []; uv = []
    for k, q in enumerate(R): v += q
    for k in range(len(R) - 1):
        for i in range(m): j = (i + 1) % m; f.append((k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i)); uv += [(a * 0.72 / m / 0.512, levels[b][1] / 0.512) for a, b in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))]
    me = bpy.data.meshes.new("column"); me.from_pydata(v, [], f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv, np.float32).ravel()); o = add("column", me, TRIM, role="dynamic")
    from bl.common import smooth; smooth(o, 42); s.block((x - 0.13, y - 0.13, z1 - 0.030), (x + 0.13, y + 0.13, z1), chamfer=0.004, skip="Z", size=S); s.make("column-blocks", TRIM, role="dynamic")


def cap(ch):
    """The dark flared metal hood over the flue, on four legs."""
    s = Sheet(); (x0, x1), (y0, y1), t = ch["x"], ch["y"], ch["top"]; cx, cy = (x0 + x1) / 2, (y0 - 0.1 + y1) / 2; hx, hy = 0.20, 0.24
    for sx in (-1, 1):
        for sy in (-1, 1): s.block((cx + sx * (hx - 0.05) - 0.012, cy + sy * (hy - 0.05) - 0.012, t + 0.06), (cx + sx * (hx - 0.05) + 0.012, cy + sy * (hy - 0.05) + 0.012, t + 0.31), chamfer=0.002)
    q = [(hx + 0.05, t + 0.285), (hx + 0.05, t + 0.30), (hx - 0.03, t + 0.33), (hx - 0.12, t + 0.40)]
    for (a, za), (b, zb) in zip(q, q[1:]):
        k = hy - hx; A = [(cx + i * a, cy + j * (a + k), za) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; B = [(cx + i * b, cy + j * (b + k), zb) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): j = (i + 1) % 4; s.face([A[i], A[j], B[j], B[i]], [(0, 0), (1, 0), (1, 1), (0, 1)])
    s.face(B, [(0, 0), (1, 0), (1, 1), (0, 1)]); s.face([(cx + i * (hx + 0.05), cy + j * (hy + 0.05), t + 0.285) for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [(0, 0), (1, 0), (1, 1), (0, 1)])
    s.block((x0 + 0.10, y1 + 0.02, 0.02), (x1 - 0.10, y1 + 0.038, 0.42), chamfer=0.003); s.block((x0 + 0.14, y1 + 0.03, 0.06), (x1 - 0.14, y1 + 0.046, 0.38), chamfer=0.004); s.block((x1 - 0.17, y1 + 0.04, 0.20), (x1 - 0.15, y1 + 0.066, 0.25), chamfer=0.003)
    s.make("chimney-metal", "metal-black-powder", role="dynamic")
