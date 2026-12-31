"""Garden shed: lap siding, trim, architectural shingles, and a bare 2x4 frame with plywood inside."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from shed import *

LAP, LIP = 0.102, 0.012; SIDING, SPRUCE, PLY = "siding-lavender-gray", "lumber-spruce", "plywood-fir"


def siding():
    V, F, T, U = [], [], [], []; r = random.Random(5)
    for w, side in enumerate(("front", "right", "back", "left")):
        half = LONG[side] / 2 - 0.004; gable = side in ("left", "right"); peak = RIDGE - 0.14 if gable else 2.185; k = 0; z = 0.0
        while z < peak - 0.005:
            z1 = min(z + LAP, peak); du, dv = r.random() * 2, r.randrange(4) * 0.125 + 0.01; edge = lambda q: half if not gable else min(half, max(0.0, (RIDGE - 0.135 - q) / FALL))
            for a, b, p, q in spans(side, -half, half, z, z1):
                lo, hi = (max(a, -edge(p)), min(b, edge(p))), (max(a, -edge(q)), min(b, edge(q)))
                if lo[1] - lo[0] < 0.004: continue
                if hi[1] < hi[0]: hi = (sum(hi) / 2,) * 2
                out = lambda h: LIP * (1 - (h - z) / LAP) + 0.0008; i = len(V); f = lambda u, h, o: at(side, u, h, o - 0.013)
                V += [f(lo[0], p, out(p)), f(lo[1], p, out(p)), f(hi[1], q, out(q)), f(hi[0], q, out(q))]; F.append((i, i + 1, i + 2, i + 3)); T.append([(u + du, h - z + dv) for u, h in ((lo[0], p), (lo[1], p), (hi[1], q), (hi[0], q))]); flat = lambda u, h: tuple(at(side, u, h + k * LIP)); U += [flat(lo[0], p), flat(lo[1], p), flat(hi[1], q), flat(hi[0], q)]
                if p == z:                                     # the lower edge of the course
                    i = len(V); V += [f(lo[0], p, 0.0002), f(lo[1], p, 0.0002), f(lo[1], p, out(p)), f(lo[0], p, out(p))]; F.append((i, i + 1, i + 2, i + 3)); T.append([(u + du, h + dv) for u, h in ((lo[0], 0), (lo[1], 0), (lo[1], LIP), (lo[0], LIP))]); U += [tuple(at(side, u, z + k * LIP - d)) for u, d in ((lo[0], LIP), (lo[1], LIP), (lo[1], 0), (lo[0], 0))]
            z += LAP; k += 1
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]; lay = bm.loops.layers.uv.new("UVMap"); S = material_spec(SIDING)["size_m"]
    for f, t in zip(F, T):
        q = bm.faces.new([vs[i] for i in f])
        for l, c in zip(q.loops, t): l[lay].uv = (c[0] / S[0], c[1] / S[1])
    me = bpy.data.meshes.new("shed-siding"); bm.to_mesh(me); bm.free(); unroll(me, U); return add("shed-siding", me, SIDING)


def trim():
    P = []
    for side in LONG:                                          # corner boards with a raised rib on both edges, and the skirt under the siding
        h = LONG[side] / 2; gable = side in ("left", "right"); zt = top(D / 2) - 0.13 if gable else 2.18
        for s in (-1, 1):
            a, b = (h - 0.095, h + 0.0155) if s > 0 else (-h - 0.0155, -h + 0.095); P.append(board("corner", side, a, b, -0.004, zt, -0.010, 0.0100, bevel=0.0015)); e = h - 0.095 if s > 0 else -h + 0.077; P.append(board("rib", side, e, e + 0.018, -0.0035, zt, 0.008, 0.0155, bevel=0.003)); e = h - 0.004 if s > 0 else -h - 0.0155; P.append(board("rib", side, e, e + 0.0195, -0.0032, zt, 0.008, 0.0158, bevel=0.003))
        for a, b, *_ in ([(-h - 0.004, DOOR[0] - CASE, 0), (DOOR[1] + CASE, h + 0.004, 0)] if side == "front" else [(-h - 0.004, h + 0.004, 0)]): P.append(board("skirt", side, a, b, -0.115, 0.004, -0.02, 0.0045 if gable else 0.0050))
    a, b, t = DOOR; P.append(board("sill", "front", a - CASE, b + CASE, -0.115, -0.006, -0.02, 0.0050))
    P += [board("case", "front", a - CASE, a, -0.03, t, -0.012, 0.037, bevel=0.003), board("case", "front", b, b + CASE, -0.03, t, -0.012, 0.037, bevel=0.003), board("case", "front", a - CASE, b + CASE, t + 0.0006, t + CASE, -0.012, 0.0375, bevel=0.003), board("cap", "front", a - CASE - 0.012, b + CASE + 0.012, t + CASE, t + CASE + 0.012, -0.012, 0.045, bevel=0.002)]
    P += [board("stop", "front", a + 0.0005, a + 0.024, 0.0, t - 0.0005, -0.125, -0.002), board("stop", "front", b - 0.024, b - 0.0005, 0.0, t - 0.0005, -0.125, -0.002), board("stop", "front", a + 0.024, b - 0.024, t - 0.024, t - 0.0005, -0.125, -0.002)]
    L = W / 2 + SIDE; run = D / 2 + OVER
    for s in (-1, 1):                                          # eaves: fascia, a drip edge under the shingles, and a soffit with fine grooves
        y = s * run; P.append(box("fascia", (-L + 0.021, y - s * 0.019, EAVE - 0.150), (L - 0.021, y, EAVE - 0.012), TRIM, bevel=0.002)); P.append(box("drip", (-L - 0.004, y - s * 0.030, EAVE - 0.040), (L + 0.004, y + s * 0.0065, EAVE - 0.0105), TRIM, bevel=0.0015))
        n = 4; w = (OVER - 0.019 + 0.012) / n
        for k in range(n): q = D / 2 - 0.012 + k * w; P.append(box("soffit", (-W / 2 + 0.003, s * q, EAVE - 0.139), (W / 2 - 0.003, s * (q + w - 0.0035), EAVE - 0.131), TRIM, bevel=0.001))
        for e in (-1, 1):                                      # rakes, plumb at the peak
            x = e * L; f = lambda yy, d: (s * yy, top(yy) - d); rake = [f(0, 0.010), f(0, 0.158), f(run + 0.019, 0.158), f(run + 0.019, 0.010)]; P.append(prism("rake", rake, *sorted((x, x - e * 0.020)), "x", TRIM, 0.002, 1))
            cap = [f(0, 0.0095), f(0, 0.050), f(run + 0.021, 0.050), f(run + 0.021, 0.0095)]; P.append(prism("rake-cap", cap, *sorted((x + e * 0.010, x - e * 0.002)), "x", TRIM, 0.002, 1))
            P.append(prism("rake-soffit", [f(0.0, 0.134), f(0.0, 0.142), f(run - 0.02, 0.142), f(run - 0.02, 0.134)], *sorted((e * (W / 2 - 0.004), x - e * 0.019)), "x", TRIM, 0.001, 1))
            P.append(prism("frieze", [f(0.0, 0.136), f(0.0, 0.176), f(D / 2 + 0.01, 0.176), f(D / 2 + 0.01, 0.136)], *sorted((e * (W / 2 - 0.010), e * (W / 2 + 0.006))), "x", TRIM, 0.001, 1))
            P.append(prism("return", [(s * (D / 2 - 0.012), EAVE - 0.146), (s * (run - 0.018), EAVE - 0.146), (s * (D / 2 - 0.012), top(D / 2) - 0.140)], *sorted((e * (W / 2 - 0.004), e * (W / 2 + 0.006))), "x", TRIM, 0.0008, 1))
    fuse("shed-trim", P)


def vents():
    """A small louvered vent high in each gable."""
    P = []; V = "plastic-graphite"
    for side in ("left", "right"):
        z0, z1, h = 2.78, 3.02, 0.165; P += [board("v", side, -h, h, z0, z0 + 0.022, -0.012, 0.016, V), board("v", side, -h, h, z1 - 0.022, z1, -0.012, 0.016, V), board("v", side, -h, -h + 0.022, z0 + 0.022, z1 - 0.022, -0.012, 0.016, V), board("v", side, h - 0.022, h, z0 + 0.022, z1 - 0.022, -0.012, 0.016, V), board("v", side, -h + 0.02, h - 0.02, z0 + 0.02, z1 - 0.02, -0.012, 0.0005, "backing-black", 0)]
        for k in range(8):
            z = z0 + 0.026 + k * 0.024; c = [at(side, u, zz, o) for u in (-h + 0.021, h - 0.021) for zz, o in ((z, 0.013), (z + 0.002, 0.0145), (z + 0.024, 0.002), (z + 0.021, 0.001))]; P.append(mesh_from("slat", c, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)], V, fix=True))
    fuse("shed-vents", P)


def roof():
    """Laminated shingles: every course has a low layer and wider raised tabs in different shades."""
    M = "shingle-charcoal-shed"; su, sv = material_spec(M)["size_m"]; V, F, T = [], [], []; r = random.Random(9); L = W / 2 + SIDE + 0.016; run = D / 2 + OVER + 0.018; s1 = math.sqrt(1 + FALL * FALL); length = run * s1; E = 0.143; n = math.ceil(length / E)
    def quad(p, t): i = len(V); V.extend(p); F.append((i, i + 1, i + 2, i + 3)); T.append(t)
    for s in (-1, 1):
        g = lambda x, d, h: Vector((x * -s, s * (run - d / s1) + s * h * FALL / s1, RIDGE - FALL * (run - d / s1) + h / s1))      # d: distance up from the eave, h: height over the roof
        for k in range(n):
            d0, d1 = k * E, min((k + 1) * E + 0.004, length); x = -L; high = r.random() < 0.5; last = 0.0
            while x < L - 1e-6:
                w = r.uniform(0.11, 0.29) if high else r.uniform(0.09, 0.20); x1 = x + w; x1 = L if x1 > L - 0.07 else x1; b = r.choices(range(6), (2, 4, 5, 5, 3, 1) if high else (0, 1, 3, 5, 5, 3))[0]; h0, h1 = (0.0085 if high else 0.0046) + r.uniform(-0.0005, 0.0009), 0.0032 if high else 0.0012; j = 0.0025 * r.uniform(-1, 1) if high else 0; du = r.random(); v0 = b * 0.17 + 0.012; band = lambda a, d: ((a + du), 1.02 - (b + 1) * 0.17 + 0.012 + d); lo = d0 + j if k else d0
                quad([g(x, lo, h0), g(x1, lo, h0), g(x1, d1, h1), g(x, d1, h1)], [band(x, 0), band(x1, 0), band(x1, d1 - lo), band(x, d1 - lo)])
                quad([g(x, lo, -0.002), g(x1, lo, -0.002), g(x1, lo, h0), g(x, lo, h0)], [band(x, 0), band(x1, 0), band(x1, h0 + .002), band(x, h0 + .002)])
                for e, o in ((x, 1), (x1, -1)):                # the cut sides of a raised tab, and every end at the gables
                    if high or abs(e) > L - 1e-6: p = [g(e, lo, 0.0), g(e, lo, h0), g(e, d1, h1), g(e, d1, 0.0)]; t = [band(0, 0), band(h0, 0), band(h1, d1 - lo), band(0, d1 - lo)]; quad(p[::o], t[::o])
                high = not high; x = x1
        for e in (-1, 1):                                      # the layers seen from the gable end
            for k in range(n): d0, d1 = k * E, min((k + 1) * E, length); p = [g(e * L, d0, -0.010), g(e * L, d1, -0.010), g(e * L, d1, 0.0), g(e * L, d0, 0.0)]; t = [(d0, 0.05), (d1, 0.05), (d1, 0.06), (d0, 0.06)]; quad(p[::e], t[::e])
        p = [g(L, 0, -0.010), g(-L, 0, -0.010), g(-L, 0, 0.0), g(L, 0, 0.0)]; quad(p[::-1], [(0, 0.05), (1, 0.05), (1, 0.06), (0, 0.06)]); p = [g(-L, 0, -0.010), g(L, 0, -0.010), g(L, 0.05, -0.010), g(-L, 0.05, -0.010)]; quad(p[::-1], [(0, 0.05), (1, 0.05), (1, 0.1), (0, 0.1)])
    m = round(2 * L / 0.145)
    for k in range(m):                                         # ridge caps, each over the end of the one before
        x0, x1 = -L + 2 * L * k / m, -L + 2 * L * (k + 1) / m + 0.02; x1 = min(x1, L); b = r.choices(range(6), (1, 3, 5, 5, 3, 1))[0]; du = r.random(); H0, H1 = 0.0155, 0.0085; pts = lambda x, h: [Vector((x, q * w, RIDGE - FALL * abs(q * w) + h + d)) for q, w, d in ((-1, 0.135, -0.003), (-1, 0.040, 0), (-1, 0.012, -0.004), (1, 0.012, -0.004), (1, 0.040, 0), (1, 0.135, -0.003))]; A, B = pts(x0, H0), pts(x1, H1); band = lambda a, c: (c + du, 1.02 - (b + 1) * 0.17 + 0.012 + a); run_ = [0, 0.119, 0.154, 0.178, 0.213, 0.332]
        for i in range(5): quad([A[i + 1], A[i], B[i], B[i + 1]][::-1], [band(0, run_[i + 1]), band(0, run_[i]), band(x1 - x0, run_[i]), band(x1 - x0, run_[i + 1])][::-1]); quad([A[i] - Z * 0.012, A[i + 1] - Z * 0.012, A[i + 1], A[i]][::-1], [band(0, 0)] * 4)
        for i in (0, 5): p = [A[i], B[i], B[i] - Z * 0.012, A[i] - Z * 0.012]; quad(p if i == 0 else p[::-1], [band(0, 0), band(.1, 0), band(.1, .01), band(0, .01)])
    o = mesh_from("shed-roof", V, F, M, T, angle=20)
    for p in o.data.polygons: p.use_smooth = False
    return o


def frame():
    """2x4 walls 16 inches on center with double top plate, rafters 24 inches on center on a ridge board."""
    P = []; low, high = THIN, PLATE - 2 * THIN; s2 = 2 * SKIN; seed = [100]; under = lambda y: top(y) - 0.145
    def wall(side, a, b, gaps, gable=False):
        def put(p, q, z, t, up=None):
            seed[0] += 1; A, B = at(side, p, z, -s2), at(side, q, t, -s2 - STUD); along = "z" if (t - z > q - p if up is None else up) else ("x" if side in ("front", "back") else "y"); P.append(lumber("stud", A, B, SPRUCE, along, seed[0], 0.0025, 1))
        doors = [g for g in gaps if g[4]]; ends = [a, *[v for g in doors for v in g[:2]], b]
        for p, q in zip(ends[::2], ends[1::2]): put(p, q, 0, low, False)
        put(a, b, high, high + THIN, False); put(a, b, high + THIN, PLATE, False); studs = [a + THIN / 2 + i * EVERY for i in range(int((b - a - THIN) / EVERY) + 1)] + [b - THIN / 2]; kings = [v for g in gaps for v in (g[0] - THIN / 2, g[1] + THIN / 2)]
        for x in kings + [x for x in studs if all(abs(x - k) > THIN for k in kings)]:
            g = next((g for g in gaps if g[0] < x < g[1]), None)
            for z, t in ([(low, g[2] - THIN), (g[3] + STUD, high)] if g else [(low, high)]):
                if t - z > 0.06 and not (g and g[4] and z == low): put(x - THIN / 2, x + THIN / 2, z, t, True)
        for g in gaps:
            if not g[4]: put(g[0], g[1], g[2] - THIN, g[2], False)
            if high - g[3] > 0.02: put(g[0], g[1], g[3], min(high, g[3] + STUD), False)
        if gable:
            for x in studs:
                t = min(under(x - THIN / 2), under(x + THIN / 2)) - 0.002
                if t - PLATE > 0.06: put(x - THIN / 2, x + THIN / 2, PLATE, t, True)
    for side in ("front", "back"): wall(side, -W / 2 + s2, W / 2 - s2, [(*h[:2], max(h[2], 0), h[3], h[2] < 0) for h in holes(side)])
    for side in ("left", "right"): wall(side, -D / 2 + s2 + STUD, D / 2 - s2 - STUD, [(*h, False) for h in holes(side)], True)
    n = round((W - 2 * s2 - THIN) / 0.61)
    for i in range(n + 1):
        x = -W / 2 + s2 + THIN / 2 + (W - 2 * s2 - THIN) * i / n
        for e in (-1, 1): seed[0] += 1; a, b = THIN / 2, D / 2 - s2; r = prism("rafter", [(e * a, under(a)), (e * a, under(a) - 0.14), (e * (b - 0.10), under(b - 0.10) - 0.14), (e * (b - 0.02), PLATE - 0.0), (e * b, PLATE), (e * b, under(b))], x - THIN / 2, x + THIN / 2, "x", SPRUCE, 0.0025, 1); P.append(wood(r, (0, e, -FALL), seed[0]))
    P.append(lumber("ridge", (-W / 2 + s2, -THIN / 2, under(0) - 0.19), (W / 2 - s2, THIN / 2, under(0) - 0.004), SPRUCE, "x", 77, 0.0025, 1)); fuse("shed-inside-frame", P)


def sheets():
    """Plywood between the studs, under the roof, and on the floor. Every sheet is one whole picture of the veneer, with a seam to the next."""
    V, F, T = [], [], []; r = random.Random(3); SX, SY = 2.44, 1.22
    def quad(p, t): i = len(V); V.extend(p); F.append(tuple(range(i, i + len(p)))); T.append(t)
    for side in ("front", "back", "left", "right"):
        h = LONG[side] / 2 - 2 * SKIN; gable = side in ("left", "right"); u = -h; k = 0
        while u < h - 1e-6:
            u1 = min(u + SY, h); off = r.random() * 2
            for z0, z1 in ((-0.01, 2.43), (2.43, 3.5)) if gable else ((-0.01, 2.327),):
                for a, b, p, q in spans(side, u + 0.0015, u1 - 0.0015, z0, z1 - 0.002):
                    lim = lambda y: top(y) - 0.140; zs = [z for z in (p, q)]
                    if gable:                                  # cut to the slope
                        cs = sorted({a, b, *([0.0] if a < 0 < b else [])})
                        for c, d in zip(cs, cs[1:]):
                            tc, td = min(q, lim(c)), min(q, lim(d))
                            if max(tc, td) <= p: continue
                            pts = [(c, p), (d, p), (d, max(td, p)), (c, max(tc, p))]
                            if q < max(lim(c), lim(d)) and q > min(lim(c), lim(d)): m = (RIDGE - 0.140 - q) / FALL; m = -m if c < 0 else m; pts = [(c, p), (d, p), (d, max(td, p)), (m, q), (c, max(tc, p))]
                            quad([at(side, x, z, -2 * SKIN) for x, z in pts][::-1], [(z + off, x - u + 0.0) for x, z in pts][::-1])
                    else: pts = [(a, p), (b, p), (b, q), (a, q)]; quad([at(side, x, z, -2 * SKIN) for x, z in pts][::-1], [(z + off, x - u) for x, z in pts][::-1])
            u = u1; k += 1
    walls = mesh_from("shed-inside-walls", V, F, "plywood-fir", T); V, F = [], []
    # Behind every seam a dark strip, 2 mm further out. The siding is one-sided, so without it daylight shines through.
    strip = lambda side, a, b, p, q: quad([at(side, x, z, -2 * SKIN + 0.002) for x, z in ((a, p), (b, p), (b, q), (a, q))][::-1], None)
    for side in ("front", "back", "left", "right"):
        h = LONG[side] / 2 - 2 * SKIN; gable = side in ("left", "right"); seams = [-h + SY * k for k in range(math.ceil(2 * h / SY))] + [h]
        for u in seams:
            for a, b, p, q in spans(side, u - 0.006, u + 0.006, -0.03, 3.5 if gable else 2.34):
                q = min(q, top(abs(u) + 0.006) - 0.135) if gable else q
                if q > p: strip(side, a, b, p, q)
        if gable: w = min(h, (RIDGE - 0.140 - 2.43) / FALL); strip(side, -w, w, 2.422, 2.438)
        for a, b, p, q in spans(side, -h, h, -0.03, 0.01): strip(side, a, b, p, q)
    slack = mesh_from("shed-inside-seams", V, F, "backing-black")
    V, F, T = [], [], []; L = W / 2 - 2 * SKIN; s1 = math.sqrt(1 + FALL * FALL)
    for e in (-1, 1):
        g = lambda x, y: Vector((x, e * y, top(y) - 0.1445)); far = D / 2 - 2 * SKIN; mid = far - 1.2 / s1
        for y0, y1, start in ((0, mid, -1.2), (mid, far, 0.0)):
            x = -L + start; x = -L + (0.6 if start else 0) - (1.22 if start else 0)
            while x < L: a, b = max(x, -L) + 0.0012, min(x + SX, L) - 0.0012; off = r.random(); p = [g(a, y0 + 0.001), g(b, y0 + 0.001), g(b, y1 - 0.001), g(a, y1 - 0.001)]; t = [(q.x - x + off, (abs(q.y) - y0) * s1) for q in p]; quad(p if e < 0 else p[::-1], t if e < 0 else t[::-1]); x += SX
    under = mesh_from("shed-inside-roof", V, F, "plywood-fir", T); V, F = [], []
    for e in (-1, 1): p = [Vector((x, e * y, top(y) - 0.140)) for x, y in ((-L, 0), (L, 0), (L, D / 2 - 2 * SKIN + 0.01), (-L, D / 2 - 2 * SKIN + 0.01))]; quad(p if e < 0 else p[::-1], None)
    over = mesh_from("shed-inside-lining", V, F, "backing-black")
    fuse("shed-inside-walls", [walls, slack]); fuse("shed-inside-roof", [under, over])
    fl = []; hx, hy = W / 2 - 2 * SKIN, D / 2 - 2 * SKIN; y = -hy; k = 0
    while y < hy - 1e-6:                                       # floor sheets, staggered
        y1 = min(y + SY, hy); x = -hx - (1.0 if k % 2 else 0)
        while x < hx - 1e-6: a, b = max(x, -hx), min(x + SX, hx); o = box("floor", (a + 0.0008, y + 0.0008, -0.019), (b - 0.0008, y1 - 0.0008, 0), "plywood-fir", bevel=0.0012); world_uv(o); uv = o.data.uv_layers[0]; q = r.random(); [setattr(l, "uv", (l.uv[0] + q, l.uv[1] + 0.31 * k)) for l in uv.data]; fl.append(o); x += SX
        y = y1; k += 1
    a, b, _ = DOOR; fl.append(lumber("threshold", (a + 0.001, -D / 2 - 0.001, -0.040), (b - 0.001, -D / 2 + 2 * SKIN - 0.001, -0.002), "lumber-treated-tan", "x", 8, 0.004)); fuse("shed-inside-floor", fl)


def base():
    P = []; M = "concrete-block-gray"; bh = 0.10
    for i, x in enumerate((-1.62, 0.34, 1.62)):
        for j, y in enumerate((-1.42, 0.0, 1.42)):             # blocks lie on their sides, so their cores show
            turn = i != 1; w, d = 0.39, 0.19; o = box("block", (x - w / 2, y - d / 2, GROUND - 0.07), (x + w / 2, y + d / 2, -0.116), M, bevel=0.004)
            for q in (-0.125, 0, 0.125): cut(o, (x + q - 0.047, y - d, GROUND + 0.014), (x + q + 0.047, y + d, -0.146))
            P.append(o)
    for y in (-D / 2 + 0.03, D / 2 - 0.03): P.append(lumber("joist", (-W / 2 + 0.02, y - 0.012, -0.116), (W / 2 - 0.02, y + 0.012, -0.02), "lumber-treated-tan", "x", 90, 0.002, 1))
    k = W / 2 - 0.01; m = D / 2 - 0.01; P.append(mesh_from("under", [(-k, -m, -0.060), (-k, m, -0.060), (k, m, -0.060), (k, -m, -0.060)], [(0, 1, 2, 3)], "lumber-treated-tan")); fuse("shed-blocks", P)


def build(): siding(); trim(); vents(); roof(); frame(); sheets(); base()
