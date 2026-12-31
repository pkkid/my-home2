"""The walls of the house from outside: tan vinyl siding, field stone at the garage and the entry, painted block below, white boards, the paneled dining bay, shutters, and the brick porch."""
from outkit import *
from bl.house import HOUSE, OPENINGS, Z, faces, mesh_of

SIDING, STONE, MORTAR, BLOCK, TRIM, BRICKS, SOFFIT = "outside-siding-tan", "outside-fieldstone", "outside-mortar-brown", "outside-block-cream", "vinyl-trim-white", "brick-red-mixed", "soffit-vinyl-vented"
SLAB = "concrete-slab-gray"
BROWN, TAUPE = "paint-43342d", "paint-6f5d50"                             # shutters, bay panels, ends of the columns, and lower keystones; upper keystones
LAP = dict(pitch=0.102, bottom=-0.3, deep=0.014); BOARD = 0.026         # how far trim stands out of the measured wall
LOW = -0.3                                                               # where the siding starts
OUT = dict(atlas="outside"); S = (0.512, 0.512); UP = Vector((0, 0, 1))


def facing(n, at): return Frame(at, UP.cross(Vector(n)), UP)               # the frame of an upright wall that looks toward n


def board(s, F, a0, a1, u0, u1, out=BOARD, base=0.0, c=0.003, skip="z", size=S):
    """A flat trim board on a wall."""
    s.block((a0, u0, base), (a1, u1, out), lambda p: F(p.x, p.y, p.z), chamfer=c, skip=skip, size=size)


def casing(s, F, a0, a1, u0, u1, w=0.06, sill=True, out=BOARD, foot=True):
    """Flat boards around an opening, the bottom one with a nose that stands out a little."""
    board(s, F, a0 - w, a0, u0, u1, out); board(s, F, a1, a1 + w, u0, u1, out); board(s, F, a0 - w, a1 + w, u1, u1 + w, out)
    if foot: board(s, F, a0 - w, a1 + w, u0 - w, u0, out)
    if sill: board(s, F, a0 - w, a1 + w, u0 - 0.022, u0 + 0.002, out + 0.024, c=0.005)


def corner(s, x, y, sx, sy, z0, z1, w=0.085, sides="xy"):
    """Two boards that meet on an outside corner of the house. sx, sy: the way out."""
    t = BOARD; q = lambda a, b: (min(a, b), max(a, b))
    if "y" in sides: X, Y = q(x - sx * w, x + sx * t), q(y, y + sy * t); s.block((X[0], Y[0], z0), (X[1], Y[1], z1), chamfer=0.005, size=(2.048, 1.024), turn=True)
    if "x" in sides: X, Y = q(x, x + sx * t), q(y - sy * w, y if "y" in sides else y + sy * 0.05); s.block((X[0], Y[0], z0), (X[1], Y[1], z1), chamfer=0.005, size=(2.048, 1.024), turn=True)


def keystone(s, F, a, u0, u1, w=0.15, out=0.05):
    """A wedge over an opening, wider at the top."""
    s.block((-1, u0, 0.0), (1, u1, out), lambda p: F(a + p.x * w / 2 * (0.62 + 0.38 * (p.y - u0) / (u1 - u0)), p.y, p.z), chamfer=0.004, skip="z", size=(0.5, 0.5))


def shutter(s, F, a, u0, u1, w):
    """Two raised panels in a frame, 28 mm thick, with a screw near each corner."""
    size = (0.5, 0.5); jit = (a * 3.1 % 0.5, u0 * 1.7 % 0.5); a0, a1 = a - w / 2, a + w / 2; mid, st, rail = u0 + (u1 - u0) * 0.52, 0.055, 0.075; top = 0.046; low = 0.034
    s.block((a0, u0, 0.018), (a1, u1, 0.020), lambda p: F(*p), size=size, at=jit, skip="Z", turn=True)
    def ring(r0, e0, r1, e1):                                       # a frame of four faces between two rectangles
        P = lambda r, e: [F(r[0], r[1], e), F(r[2], r[1], e), F(r[2], r[3], e), F(r[0], r[3], e)]; Q = lambda r: [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]; A, B, qa, qb = P(r0, e0), P(r1, e1), Q(r0), Q(r1)
        for i in range(4): j = (i + 1) % 4; s.face([A[i], A[j], B[j], B[i]], [((q[1] + jit[0]) / 0.5, (q[0] + jit[1]) / 0.5) for q in (qa[i], qa[j], qb[j], qb[i])])
        return B, qb
    full = (a0, u0, a1, u1); ring(full, 0.020, full, top - 0.003); cut = (a0 + 0.003, u0 + 0.003, a1 - 0.003, u1 - 0.003); ring(full, top - 0.003, cut, top)
    P1, P2 = (a0 + st, u0 + rail, a1 - st, mid - rail / 2), (a0 + st, mid + rail / 2, a1 - st, u1 - rail); flat = lambda pts: s.face([F(x, u, top) for x, u in pts], [((u + jit[0]) / 0.5, (x + jit[1]) / 0.5) for x, u in pts])
    flat([(cut[0], cut[1]), (cut[2], cut[1]), (cut[2], P1[1]), (cut[0], P1[1])]); flat([(cut[0], P1[3]), (cut[2], P1[3]), (cut[2], P2[1]), (cut[0], P2[1])]); flat([(cut[0], P2[3]), (cut[2], P2[3]), (cut[2], cut[3]), (cut[0], cut[3])])
    for P in (P1, P2):
        flat([(cut[0], P[1]), (P[0], P[1]), (P[0], P[3]), (cut[0], P[3])]); flat([(P[2], P[1]), (cut[2], P[1]), (cut[2], P[3]), (P[2], P[3])]); g = lambda r, d: (r[0] + d, r[1] + d, r[2] - d, r[3] - d)
        ring(P, top, g(P, 0.006), low); ring(g(P, 0.006), low, g(P, 0.013), low); B, q = ring(g(P, 0.013), low, g(P, 0.048), top - 0.002); s.face(B, [((v[1] + jit[0]) / 0.5, (v[0] + jit[1]) / 0.5) for v in q])
    for x in (a0 + 0.028, a1 - 0.028):
        for u in (u0 + 0.045, u1 - 0.045): s.block((x - 0.006, u - 0.006, top), (x + 0.006, u + 0.006, top + 0.003), lambda p: F(*p), chamfer=0.0025, skip="z", size=size)


def cells(rects, rnd, w=0.27, h=0.19):
    """An uneven field of stones over a wall, as polygons in its plane, each cut to the rectangles."""
    x0, x1, y0, y1 = min(r[0] for r in rects) - 0.5, max(r[1] for r in rects) + 0.5, min(r[2] for r in rects) - 0.5, max(r[3] for r in rects) + 0.5; seeds = []
    for j in range(math.ceil((y1 - y0) / h)):
        for i in range(math.ceil((x1 - x0) / w)):
            if rnd.random() < 0.10: continue                       # a gap in the grid makes the stones around it larger
            seeds.append((x0 + (i + 0.5 * (j % 2) + rnd.uniform(-0.05, 1.05)) * w, y0 + (j + rnd.uniform(-0.05, 1.05)) * h))
    P = np.array(seeds); K = np.array([1.0, w / h * 0.92]); Q = P * K                      # stones lie flat, so the distance up counts more
    for r in rects:
        near = np.nonzero((P[:, 0] > r[0] - 0.4) & (P[:, 0] < r[1] + 0.4) & (P[:, 1] > r[2] - 0.4) & (P[:, 1] < r[3] + 0.4))[0]
        for i in near:
            poly = [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
            for j in np.argsort(((Q - Q[i]) ** 2).sum(1))[1:26]:
                n = (Q[j] - Q[i]) * K; c = ((Q[j] ** 2).sum() - (Q[i] ** 2).sum()) / 2; out = []; side = lambda p: p[0] * n[0] + p[1] * n[1] - c
                for p, q in zip(poly, poly[1:] + poly[:1]):
                    a, b = side(p), side(q)
                    if a <= 0: out.append(p)
                    if (a < 0 < b) or (b < 0 < a): t = a / (a - b); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
                poly = out
                if len(poly) < 3: break
            if len(poly) > 2: yield poly


def stones(s, mortar, F, rects, rnd, proud=0.05):
    """Field stones in deep joints: every stone is its own shape, a little rounded and a little tilted."""
    for a0, a1, u0, u1 in rects: mortar.face([F(a0, u0, 0.018), F(a1, u0, 0.018), F(a1, u1, 0.018), F(a0, u1, 0.018)], [(a0 * 2, u0 * 2), (a1 * 2, u0 * 2), (a1 * 2, u1 * 2), (a0 * 2, u1 * 2)])
    for poly in cells(rects, rnd):
        area = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2
        if area < 0.0012: continue
        c = Vector((sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))); joint = 0.008; pts = [Vector(p) for p in poly]
        def inset(P, d): return [p + (c - p) * min(0.45, d / max((c - p).length, 1e-6)) for p in P]
        ring = inset(pts, joint); soft = []
        for i in range(len(ring)):                                   # corners cut off, uneven sides
            p, q = ring[i], ring[(i + 1) % len(ring)]
            if (q - p).length < 0.03: soft.append((p + q) / 2); continue
            soft += [p.lerp(q, 0.18), p.lerp(q, 0.82)] if (q - p).length < 0.13 else [p.lerp(q, 0.14), p.lerp(q, 0.5) + (c - p.lerp(q, 0.5)).normalized() * rnd.uniform(-0.003, 0.007), p.lerp(q, 0.86)]
        top, tx, ty = proud - rnd.uniform(0, 0.012), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05); k = rnd.randrange(16); r = 0.17; ju, jv = (k % 4) * 0.5 + 0.25 + rnd.uniform(-0.07, 0.07), (k // 4) * 0.5 + 0.25 + rnd.uniform(-0.07, 0.07); turn = rnd.uniform(-0.4, 0.4); ct, st = math.cos(turn), math.sin(turn); wide = max((p - c).length for p in soft); g = min(1.0, r / wide)
        uv = lambda p: ((ju + ((p.x - c.x) * ct - (p.y - c.y) * st) * g) / 2, (jv + ((p.x - c.x) * st + (p.y - c.y) * ct) * g) / 2); out = lambda p, e: F(p.x, p.y, e + (p.x - c.x) * tx + (p.y - c.y) * ty)
        A, B = inset(soft, 0.006), inset(soft, 0.020); levels = [(soft, lambda p: F(p.x, p.y, 0.012)), (soft, lambda p: out(p, top - 0.014)), (A, lambda p: out(p, top - 0.005)), (B, lambda p: out(p, top))]; n = len(soft)
        for (P, f), (Q, h) in zip(levels, levels[1:]):
            for i in range(n):
                j = (i + 1) % n; low = P is Q; a, b = (inset(soft, -0.004), soft) if low else (P, Q); s.face([f(P[i]), f(P[j]), h(Q[j]), h(Q[i])], [uv(P[i]), uv(P[j]), uv(Q[j]), uv(Q[i])], [F(*a[i]), F(*a[j]), F(*b[j]), F(*b[i])])
        s.face([out(p, top) for p in B], [uv(p) for p in B], [F(*p) for p in B])


def nose(s, a, b, z, rnd, deep=0.20, thick=0.057, over=0.025):
    """Bricks side by side on the edge of a step, their front rounded. a, b: the edge as seen from in front, from left to right."""
    a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; m = Vector((d.y, -d.x)); n = round(L / 0.102); w = L / n; r = thick / 2 - 0.002; bs = material_spec(BRICKS)["size_m"]
    prof = [(-deep, 0.0), (over - r, 0.0), *[(over - r + r * math.sin(t), -r + r * math.cos(t)) for t in (math.pi / 6 * k for k in range(1, 7))], (0.0, -2 * r)]; run = [0.0]
    for p, q in zip(prof, prof[1:]): run.append(run[-1] + math.dist(p, q))
    for i in range(n):
        x0, x1, j = i * w + 0.004, (i + 1) * w - 0.004, rnd.uniform(-0.001, 0.001); row, col = rnd.randrange(30), rnd.randrange(10); u0, v0 = (col + (0 if row % 2 else 0.5)) * BRICK[0] + 0.012, row * BRICK[1] + 0.012
        at = lambda x, p: (*(a + d * x + m * p[0]), z + p[1] + j); uv = lambda x, l: ((u0 + min(l * 0.68, 0.178)) / bs[0], (v0 + (x - x0) * 0.45) / bs[1]); flat = lambda x, l: (*(a + d * x), z - l)
        for (p, l0), (q, l1) in zip(zip(prof, run), [*zip(prof, run)][1:]): s.face([at(x0, q), at(x1, q), at(x1, p), at(x0, p)], [uv(x0, l1), uv(x1, l1), uv(x1, l0), uv(x0, l0)], [flat(x0, l1), flat(x1, l1), flat(x1, l0), flat(x0, l0)])
        for x, f in ((x0, 1), (x1, -1)): q = [at(x, p) for p in prof]; s.face(q[::f] if f < 0 else q, [(u0 / bs[0], v0 / bs[1])] * len(q), [flat(x + (-0.001 if f > 0 else 0.001) * (k > 0), l) for k, l in enumerate(run)][::1 if f > 0 else -1])


def porch(red, joint, brown, trim, soft, rnd):
    size = material_spec(BRICKS)["size_m"]; box = lambda a0, a1, u0, u1: [(a0, u0), (a1, u0), (a1, u1), (a0, u1)]; none = np.zeros((0, 3, 3)); slab, step = HOUSE["porch"]["slab"], HOUSE["porch"]["step"]
    for p, back, mv in ((slab, -0.107, (1, 2)), (step, -1.326, (5, 7))):
        xs, ys = zip(*p["outline"]); x0, x1, y0, z = min(xs), max(xs), min(ys), p["top_z"]; top = z - 0.057
        for F, a, b, k in ((wall("y", y0, -1), x0, x1, 0), (wall("x", x0, -1), -back, -y0, 3), (wall("x", x1, 1), y0, back, 6)): bricks(red, Region(none, F, more=[box(a, b, -0.75, top)]), -0.75, top, 0.0, size, (mv[0] + k, mv[1]), bond=-a)
        flat = Frame((0, 0, z - 0.002), (1, 0, 0), (0, 1, 0)); bricks(red, Region(none, flat, more=[box(x0 + 0.21, x1 - 0.21, y0 + 0.205, back)]), y0 + 0.205, back, 0.0, size, (mv[0] + 2, mv[1] + 3), bond=0.05)
        nose(red, (x0, y0), (x1, y0), z, rnd); nose(red, (x0, back), (x0, y0 + 0.202), z, rnd); nose(red, (x1, y0 + 0.202), (x1, back), z, rnd)
        joint.block((x0 + 0.01, y0 + 0.01, -0.75), (x1 - 0.01, back, z - 0.012), skip="zY", size=(0.5, 0.5))
    for q in HOUSE["porch"]["columns"]:                               # white square posts with brown boards around both ends
        (x, y), h = q["xy"], q["size"] / 2; z0, z1 = q["z"]; trim.block((x - h, y - h, z0), (x + h, y + h, z1), chamfer=0.006, skip="zZ", size=S)
        for a, b in ((z0 + 0.002, z0 + 0.135), (z1 - 0.115, z1 - 0.001)): brown.block((x - h - 0.018, y - h - 0.018, a), (x + h + 0.018, y + h + 0.018, b), chamfer=0.004, size=(0.5, 0.5))
    x0, x1, z = -1.80, 1.862, 2.455                                      # the beam over them, and the ceiling behind it
    trim.block((x0, -1.285, 2.36), (2.80, -1.035, 2.56), chamfer=0.004, size=S, skip="Z"); trim.block((x0 - 0.012, -1.30, 2.505), (2.80, -1.285, 2.56), chamfer=0.003, size=S)
    n = 0.3048; soft.face([(x0, -0.11, z), (x1, -0.11, z), (x1, -1.04, z), (x0, -1.04, z)], [(p[0] / n, p[1] / n) for p in ((x0, -0.11), (x1, -0.11), (x1, -1.04), (x0, -1.04))]); trim.block((x0, -0.875, 2.36), (x0 + 0.024, -0.11, 2.46), chamfer=0.003, size=S)
    low = lambda y: slope("great-front", y, DEEP); trim.face([(x0, -0.86, 2.36), (x0, -1.29, 2.36), (x0, -1.29, low(-1.29) + 0.01), (x0, -0.86, low(-0.86) + 0.01)], [(0, 0), (0.8, 0), (0.8, 0.3), (0, 0.8)])      # the end of the porch under its roof


def bay(trim, brown):
    """The dining bay: white boards around the windows, dark panels above and below them."""
    b = HOUSE["dining_bay"]; P = [Vector(p) for p in b["plan"]]; u0, u1 = b["bottom"], b["top"]; names = ("dining-window-left", "dining-window", "dining-window-right")
    for (p, q), id in zip(((P[1], P[2]), (P[2], P[3]), (P[3], P[4])), names):
        L = (q - p).length; d = (q - p) / L; F = Frame((*p, 0), (*d, 0), UP); o = OPENINGS[id]; c = (Vector(o["center"]) - p).dot(d); h = o["width"] / 2; w0, w1 = c - h, c + h; z0, z1 = o["bottom"], o["top"]; e = 0.012; g = 0.03 if o["width"] < 0.8 else 0.08
        for r in ((0, w0, u0, u1), (w1, L, u0, u1), (w0, w1, u0, z0), (w0, w1, z1, u1)): board(trim, F, *r, out=e, c=0.0, skip="zxXyY")
        for a0, a1 in ((-0.004, w0 - 0.045), (w1 + 0.045, L + 0.004)): board(trim, F, a0, a1, u0, u1, out=0.034, skip="z", base=0.004)      # the wide upright boards
        casing(trim, F, w0, w1, z0, z1, 0.045, out=0.030)
        for a, b_ in ((-0.255, 0.215), (2.175, 2.305)): board(brown, F, w0 - g + 0.03, w1 + g - 0.03, a, b_, out=0.018, size=(0.5, 0.5))
        for a, b_ in ((u0, -0.27), (0.23, z0 - 0.045), (z1 + 0.045, 2.16), (2.32, u1)): board(trim, F, w0 - 0.05, w1 + 0.05, a, b_, out=0.028)
    under = [(*p, u0) for p in P[1:5]]; trim.face(under[::-1], [(p[0] / S[0], p[1] / S[1]) for p in under[::-1]])


def vent(trim, brown):
    """The arched louver in the garage gable."""
    F = wall("y", -3.158, -1); a, r, z0, z1, w = -8.736, 0.26, 3.02, 3.66, 0.085; R = r + w; n = 24; out = 0.045
    arc = lambda R_, e: [F(a - R_ * math.cos(math.pi * i / n), z1 + R_ * math.sin(math.pi * i / n), e) for i in range(n + 1)]
    for r0, e0, r1, e1 in ((R, 0.0, R, out), (R, out, r, out), (r, out, r, 0.0)):
        A, B = arc(r0, e0), arc(r1, e1)
        for i in range(n): t0, t1 = i * R * math.pi / n / 0.5, (i + 1) * R * math.pi / n / 0.5; trim.face([A[i], B[i], B[i + 1], A[i + 1]][::-1], [(t0, 0), (t0, 0.17), (t1, 0.17), (t1, 0)][::-1], [F(a + (i + q) * 0.05, z1 + 1 + k, 5) for q, k in ((0, 0), (0, 0.09), (1, 0.09), (1, 0))][::-1])
    for x in (a - R, a + r): board(trim, F, x, x + w, z0, z1, out=out, c=0.002)
    board(trim, F, a - R - 0.02, a + R + 0.02, z0 - 0.075, z0, out=out + 0.012)
    k = 0; u = z0
    while u < z1 + r - 0.03:                                          # slats that throw the rain off
        half = r if u + 0.04 < z1 else math.sqrt(max(r * r - (u + 0.04 - z1) ** 2, 0)); half = max(half, 0.03); trim.block((a - half, 0, 0), (a + half, 0.052, 0.008), lambda p, u=u: F(p.x, u + p.y * 0.86, 0.030 - p.y * 0.46 + p.z * 0.8), size=S); u += 0.046
    brown.face([F(a - r, z0, 0.004), F(a + r, z0, 0.004), F(a + r, z1, 0.004), *[F(a + r * math.cos(math.pi * i / 12), z1 + r * math.sin(math.pi * i / 12), 0.004) for i in range(1, 12)], F(a - r, z1, 0.004)], [(0, 0)] * 15)


def build(C):
    W = faces("outside", ""); B = faces("block", ""); rnd = random.Random(7); side, trim, brown, taupe, stone, mortar, red, soft, base, posts = (Sheet() for _ in range(10)); box = lambda a0, a1, u0, u1: [(a0, u0), (a1, u0), (a1, u1), (a0, u1)]
    N = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0))}
    bad = lambda c: c[0] > 6.65 or (c[0] > 6.5 and 4.3 < c[1] < 5.91)                # in the plain house a thin shell stands around the chimney, taller than it is
    back = np.array([t for t in W if not bad(t.mean(0))], np.float32); mesh_of("back-outside", back, SIDING, role="dynamic")      # the measured house just behind everything, so no light gets in
    def lap(axis, value, sgn, u0=LOW, **kw): r = Region(coplanar(W, tuple(sgn * N[axis]), sgn * value), wall(axis, value, sgn), **kw); siding(side, r, u0, 9, LAP["pitch"], LAP["bottom"], LAP["deep"], rnd)
    for axis, v, s_, u0 in (("x", -7.959, -1, LOW), ("x", -12.123, -1, LOW), ("x", -5.97, -1, 4), ("x", -5.521, -1, 3), ("x", -0.845, -1, 3), ("x", 2.864, -1, LOW), ("y", 0.0, -1, 3), ("y", -0.719, -1, 5.0), ("y", -0.872, -1, 2.6), ("y", -1.329, -1, LOW), ("y", 0.6, -1, 4), ("y", -3.158, -1, 2.3), ("y", 3.635, 1, LOW),
                             ("y", 7.882, 1, LOW), ("x", -5.364, 1, LOW), ("x", -5.35, 1, 2.4), ("x", -1.748, 1, 2.6), ("x", 0.846, 1, 3), ("x", 1.862, 1, 2.6), ("x", 1.529, 1, LOW), ("x", -1.001, -1, LOW)): lap(axis, v, s_, u0)
    lap("x", 6.638, 1, more=[[(4.30, LOW), (5.91, LOW), (5.91, slope("great-back", 5.91, DEEP)), (4.30, slope("great-back", 4.30, DEEP))]])      # behind the chimney
    H = HOUSE["chase"]; xs, ys = zip(*H["plan"]); cx, c0, c1, top = max(xs), min(ys), max(ys), H["top"]; none = np.zeros((0, 3, 3))
    for F, a, b, hi in ((wall("x", cx, 1), c0, c1, top + 0.05), (wall("y", c0, -1), 6.638, cx, top + 0.3), (wall("y", c1, 1), -cx, -6.638, top + 0.3)): siding(side, Region(none, F, more=[box(a, b, LOW, hi)]), LOW, 9, LAP["pitch"], LAP["bottom"], LAP["deep"], rnd, seams=False)
    soft.face([(6.63, c1, LOW), (cx, c1, LOW), (cx, c0, LOW), (6.63, c0, LOW)], [(0, 0), (2, 0), (2, 5), (0, 5)])                          # it hangs over the block wall
    p = [Vector(q) for q in HOUSE["nook"]["plan"]]; nz = HOUSE["nook"]["bottom"]
    for a, b in zip(p[1:4], p[2:5]):                                   # the small bay at the back
        d = (a - b).normalized(); n = Vector((-d.y, d.x, 0)); n = -n if n.y < 0 else n; r = Region(coplanar(W, tuple(n), n.dot(Vector((*a, 0)))), facing(n, (*a, 0))); siding(side, r, LOW, 9, LAP["pitch"], LAP["bottom"], LAP["deep"], rnd, seams=False)
    q = [(*v, nz) for v in p[1:5]]; q += [(p[4].x, 7.87, nz), (p[1].x, 7.87, nz)]; q = q if (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[1])).z < 0 else q[::-1]; soft.face(q, [(v[0] / 0.3048, v[1] / 0.3048) for v in q])

    # ------------------------------------------------ painted block
    def gaps(level_wall):
        """Openings of the basement on one wall, in plane coordinates. The plain house does not cut them all the way through."""
        out = []
        for o in OPENINGS.values():
            if o["level"] != "basement" or "outside" not in o["rooms"] or o["wall"] != level_wall: continue
            f = {"back": lambda c: -c[0], "right": lambda c: c[1], "left": lambda c: -c[1]}[level_wall](o["center"]); h = o["width"] / 2; z = Z["basement"]; out.append(box(f - h, f + h, z + o["bottom"], z + o["top"]))
        return out
    def blocks(axis, v, sgn, low, out=0.0, **kw):
        r = Region(coplanar(B, tuple(sgn * N[axis]), sgn * v), wall(axis, v + sgn * out, sgn), **kw); uv = lambda a, u: (a / 1.624, (u - LOW) / 0.812)
        for a, b, spans in r.rows(low, LOW):
            for l0, l1, r0, r1 in spans: base.face([r.F(l0, a), r.F(r0, a), r.F(r1, b), r.F(l1, b)], [uv(l0, a), uv(r0, a), uv(r1, b), uv(l1, b)])
    blocks("x", -7.956, -1, -3.0, without=gaps("left")); blocks("x", -12.103, -1, -2.0, out=0.016, more=[box(-3.631, -3.60, -2.0, LOW)]); blocks("y", 3.615, 1, -2.4, out=0.016, more=[box(12.09, 12.119, -2.4, LOW)]); blocks("y", 7.879, 1, -3.0, without=gaps("back")); blocks("x", -5.384, 1, -1.0, out=0.036); blocks("y", -0.92, -1, -1.1); blocks("x", 6.634, 1, -3.0, more=[box(4.343, 5.867, -3.0, LOW)], without=gaps("right"))
    F = wall("y", -0.105, -1); q = box(-5.384, -1.70, -1.2, LOW - 0.02); base.face([F(*v) for v in q], [(v[0] / 1.624, (v[1] - LOW) / 0.812) for v in q])      # under the dining bay, which hangs a hand above the ground
    r = Region(none, wall("y", -1.309, -1), more=[box(2.88, 6.634, -1.2, LOW)]); u = lambda a, z: (a / 1.624, (z - LOW) / 0.812); base.face([r.F(a, z) for a, z in box(2.88, 6.634, -1.2, LOW)], [u(a, z) for a, z in box(2.88, 6.634, -1.2, LOW)])      # the study stands on a wall of its own
    for x, s_ in ((6.634, 1), (2.88, -1)): F = wall("x", x, s_); a = sorted((s_ * -1.309, s_ * -0.9)); base.face([F(*q) for q in box(*a, -1.2, LOW)], [u(*q) for q in box(*a, -1.2, LOW)])

    # ------------------------------------------------ field stone
    door = OPENINGS["garage-overhead"]; g0, g1 = door["center"][0] - door["width"] / 2, door["center"][0] + door["width"] / 2; G = Z["garage"] + door["top"]; w = 0.10
    stones(stone, mortar, wall("y", -3.158, -1), [(-12.123, g0 - w, -0.62, G + w), (g1 + w, -5.364, -0.62, G + w)], rnd)
    stones(stone, mortar, wall("y", -0.11, -1), [(-5.35, -5.035, -0.7, 2.42), (-2.19, -1.77, -0.7, 2.42), (-1.77, -0.915, -0.19, 2.45), (0.915, 1.862, -0.19, 2.45)], rnd); stones(stone, mortar, wall("y", -0.82, -1), [(1.862, 2.864, -0.75, 2.30)], rnd); stones(stone, mortar, wall("x", 1.862, -1), [(0.11, 0.82, -0.7, 2.45)], rnd)

    # The front of the garage below the door and behind the stones, down into the ground. Without it one looks under the door and through the house. Lit live, so the baked walls keep their light
    sill, ends = Sheet(), Sheet(); sill.block((g0 - w, -3.20, -1.0), (g1 + w, -3.13, Z["garage"] - 0.0015), chamfer=0.004, skip="zY", size=material_spec(SLAB)["size_m"]); sill.make("garage-slab-edge", SLAB, role="dynamic")
    for x0, x1 in ((-12.119, -12.09), (-5.40, -5.348)): ends.block((x0, -3.174, -1.0), (x1, -3.136, LOW), skip="zY", size=(1.624, 0.812))
    ends.make("foundation-corners", BLOCK, role="dynamic")

    # ------------------------------------------------ boards
    Fg, Fu, Fs, Fd = wall("y", -3.158, -1), wall("y", -0.872, -1), wall("y", -1.329, -1), wall("y", -0.719, -1)
    board(trim, Fg, -12.123 - 0.02, -5.364 + 0.02, G + w, 2.275, out=0.062); board(trim, Fg, -12.123 - 0.03, -5.364 + 0.03, 2.20, 2.275, out=0.075)
    casing(trim, Fg, g0, g1, Z["garage"] - 0.01, G, w, sill=False, out=0.066, foot=False); [board(trim, wall("x", x, s_), *sorted((s_ * -3.20, s_ * -2.95)), Z["garage"], G, out=0.018, skip="z") for x, s_ in ((g0, 1), (g1, -1))]; trim.block((g0, -3.20, G - 0.018), (g1, -2.95, G), size=S, skip="Z"); keystone(brown, Fg, (g0 + g1) / 2, G + 0.015, G + 0.245, 0.24, 0.092)
    board(trim, Fu, -5.521 - 0.02, -1.748 + 0.02, 2.42, 2.645, base=-0.01); board(trim, Fu, -5.521 - 0.02, -1.748 + 0.02, 2.62, 2.65, out=0.040)      # between the floors
    for x, s_ in ((-5.521, -1), (-1.748, 1)): F = wall("x", x, s_); a = sorted((s_ * -0.872, s_ * -0.11)); board(trim, F, *a, 2.42, 2.645)
    for F, a0, a1, z, h in ((Fu, -5.521, -1.748, 4.93, 0.14), (Fs, 2.864, 6.638, 2.30, 0.16), (wall("y", -0.82, -1), 1.862, 2.864, 2.30, 0.13), (wall("y", 0.0, -1), -1.748, -0.845, 4.98, 0.16), (wall("y", 0.0, -1), 0.846, 1.862, 4.98, 0.16)): board(trim, F, a0, a1, z - h, z)      # friezes under the eaves
    for x, y, sx, sy, z0, z1, sides in ((-12.123, -3.158, -1, -1, LOW, 2.27, "x"), (-12.123, 3.635, -1, 1, LOW, 2.27, "xy"), (-7.959, 7.882, -1, 1, LOW, 4.97, "xy"), (6.638, 7.882, 1, 1, LOW, slope("great-back", 8.169, DEEP) + 0.01, "xy"), (6.638, -1.329, 1, -1, LOW, 2.15, "xy"), (2.864, -1.329, -1, -1, LOW, 2.15, "xy"), (-5.521, -0.872, -1, -1, 2.64, 4.80, "xy"), (-1.748, -0.872, 1, -1, 2.64, 4.80, "xy"),
                                       (1.862, 0.0, 1, -1, 3.2, 4.83, "xy"), (1.862, 7.882, 1, 1, slope("great-back", 7.9), 4.97, "xy"), (cx, c0, 1, -1, LOW, 3.3, "xy"), (cx, c1, 1, 1, LOW, 3.3, "xy"), (-5.364, -3.158, 1, -1, LOW, 2.27, "x")): corner(posts, x, y, sx, sy, z0 - 0.008, z1, sides=sides)
    for x, y, sx, sy, z0, z1 in ((-7.959, 3.635, -1, 1, LOW, 2.6), (2.864, -0.82, -1, -1, LOW, 2.2), (6.638, c0, 1, -1, LOW, 3.6), (6.638, c1, 1, 1, LOW, 3.6)): posts.block((min(x, x + sx * 0.024), min(y, y + sy * 0.024), z0), (max(x, x + sx * 0.024), max(y, y + sy * 0.024), z1), chamfer=0.004, size=(2.048, 1.024))      # inner corners
    for a, b in zip(p[1:4], p[2:5]):                                   # slim posts on the bent corners of the small bay
        d = (a - b).normalized(); n = Vector((-d.y, d.x, 0)); n = -n if n.y < 0 else n; F = facing(n, (*a, 0)); x = sorted(F.back((*q, 0))[0] for q in (a, b)); [board(posts, F, *r, LOW - 0.008, 2.62, out=0.022, size=(2.048, 1.024)) for r in ((x[0] - 0.008, x[0] + 0.05), (x[1] - 0.05, x[1] + 0.008))]
        board(trim, F, x[0] - 0.01, x[1] + 0.01, 2.50, 2.625, out=0.030)

    # ------------------------------------------------ openings
    SKIN = {"back": 7.879, "right": 6.634, "left": -7.956}
    for o in OPENINGS.values():
        id = o["id"]
        if "outside" not in o["rooms"] or id.startswith(("dining-", "front-", "garage-over")) or o.get("glass_block"): continue
        ang = math.radians(o.get("angle", 0)); f = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}[o["wall"]]; n = Vector((f[0] * math.cos(ang) - f[1] * math.sin(ang), f[0] * math.sin(ang) + f[1] * math.cos(ang), 0)); c = Vector((*o["center"], 0)) + n * (o["depth"] / 2)
        if o["level"] == "basement": c[0 if f[0] else 1] = SKIN[o["wall"]]
        F = facing(n, c); h = o["width"] / 2; z = Z[o["level"]]; z0, z1 = z + o["bottom"], z + o["top"]; door_ = "door" in o["kind"]; low = o["level"] == "basement"
        casing(trim, F, -h, h, z0, z1, 0.10 if low else 0.06, sill=not door_, foot=not door_, out=0.030 if low else BOARD)
        if id.startswith("bedroom-3"): keystone(taupe, F, 0, z1 + 0.012, 4.925, 0.15, 0.045)
        if id == "study-window": keystone(brown, F, 0, z1 + 0.012, 2.292, 0.17, 0.045)
    F = wall("y", -0.11, -1); casing(trim, F, -0.8255, 0.8255, 0.0, 2.37, 0.09, sill=False, out=0.066, foot=False); trim.block((-0.92, -0.20, -0.075), (0.92, -0.04, -0.004), chamfer=0.006, skip="z", size=S)
    # the dormer over the door: a white panel around its window
    o = OPENINGS["foyer-dormer-window"]; h = o["width"] / 2; z0, z1 = Z["upper"] + o["bottom"], Z["upper"] + o["top"]; e = 0.853
    for r in ((-e, -h, 3.05, 5.07), (h, e, 3.05, 5.07), (-h, h, 3.05, z0), (-h, h, z1, 5.07)): board(trim, Fd, *r, out=0.020, skip="z" + ("xX" if r[0] == -h else ""))
    for x, s_ in ((-0.845, -1), (0.846, 1)): F = wall("x", x, s_); a = sorted((s_ * -0.745, s_ * -0.66)); board(trim, F, *a, 3.05, 4.90, out=0.022)
    keystone(taupe, Fd, 0, z1 + 0.012, 5.06, 0.15, 0.05)
    o = OPENINGS["study-window"]; h = o["width"] / 2 + 0.06 + 0.012 + 0.19
    for x in (o["center"][0] - h, o["center"][0] + h): shutter(brown, Fs, x, o["bottom"] - 0.05, o["top"] + 0.05, 0.38)
    bay(trim, brown); vent(trim, brown); porch(red, mortar, brown, trim, soft, rnd)
    n = 0.3048; soft.face([(x, y, 2.419) for x, y in ((-5.521, -0.1), (-1.75, -0.1), (-1.75, -0.872), (-5.521, -0.872))], [(x / n, y / n) for x, y in ((-5.521, -0.1), (-1.75, -0.1), (-1.75, -0.872), (-5.521, -0.872))])      # under the bedroom that reaches out over the bay

    side.make("siding", SIDING, **OUT); posts.make("corner-posts", SIDING, **OUT); stone.make("stones", STONE, density=1.2, **OUT); mortar.make("mortar", MORTAR, density=0.6, **OUT); base.make("foundation", BLOCK, density=0.7, **OUT); trim.make("trim-walls", TRIM, **OUT)
    brown.make("trim-brown", BROWN, **OUT); taupe.make("keystones", TAUPE, role="dynamic"); red.make("porch-brick", BRICKS, density=1.2, **OUT); soft.make("soffits-low", SOFFIT, density=0.8, **OUT)
