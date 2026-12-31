"""The roofs: courses of charcoal shingles, ridge caps, white rakes, soffits, gutters and downspouts, flashing, and the small shingled strips across the feet of the gables."""
from outkit import *
from outwalls import OUT, S, SIDING, SOFFIT, TRIM, UP, facing
from bl.house import HOUSE, faces, mesh_of, sweep

DARK, METAL = "shingle-architectural-charcoal", "metal-bronze-dark"
STEP, THICK, LIP = 0.143, 0.0075, 0.036


def build(C):
    R = faces("roof", ""); rnd = random.Random(11); dark, white, soft, tin, tan = (Sheet() for _ in range(5)); T, K_ = ROOFS, 0.3048
    m, g, sd, st, bd, dm = (T[k] for k in ("main-front", "great-front", "side-front", "study-left", "bedroom-left", "dormer-left")); gl, gr = T["garage-left"], T["garage-right"]
    n = np.cross(R[:, 1] - R[:, 0], R[:, 2] - R[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    mesh_of("roof-boards", R[n[:, 2] <= 0.2], TRIM, atlas="outside"); mesh_of("back-roof", R[n[:, 2] > 0.2], TRIM, role="dynamic")      # edges and undersides, and the boards under the shingles

    # ------------------------------------------------ shingles
    ends = {}                                                         # gables, where shingles reach a little past the boards: (axis along the eave, place, way out)
    for t in planes(R, n):
        q = t.reshape(-1, 3); v = np.cross(t[0, 1] - t[0, 0], t[0, 2] - t[0, 0]); v = Vector(v / np.linalg.norm(v)); u = Vector((-v.x * v.z, -v.y * v.z, v.x ** 2 + v.y ** 2)).normalized(); a = u.cross(v); low = Vector(q[np.argmin(q[:, 2])].tolist()); F = Frame(low, a, u); lone = Region(t, F); more = []
        if lone.high < 0.15: continue
        for y0, y1, spans in lone.rows(0, 0.012):
            for l0, l1, r0, r1 in spans: more.append([(min(l0, l1), -LIP), (max(r0, r1), -LIP), (max(r0, r1), 0.01), (min(l0, l1), 0.01)])      # past the lower edge
        for axis, places in RAKES.items():
            if abs(a[axis]) < 0.99: continue
            for place, out in places:
                k = (place - low[axis]) / a[axis]; way = out * (1 if a[axis] > 0 else -1); on = [p for tri in lone.T for p in tri if abs(p[0] - k) < 0.004]
                if len(on) > 1: lo, hi = min(p[1] for p in on), max(p[1] for p in on); x = sorted((k - way * 0.002, k + way * LIP)); more.append([(x[0], lo - (LIP if lo < 0.01 else 0)), (x[1], lo - (LIP if lo < 0.01 else 0)), (x[1], hi), (x[0], hi)])
        shingles(dark, Region(t, F, more=more), STEP, THICK, rnd, start=-LIP)

    def ridge(a, b, w=0.15):
        """Short bent shingles, one after the other. a: the end they start from."""
        a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; count = round(L / STEP); s = L / count; side = Vector((-d.y, d.x, 0)).normalized()
        for i in range(count):
            p, q = a + d * i * s, a + d * (i + 1) * s + d * 0.01; row, ju = rnd.randrange(8), rnd.random(); h0, h1 = 0.024, 0.012
            for k, fall in ((1, a_fall(a, side)), (-1, a_fall(a, -side))):
                o = side * k * w - UP * w * fall; top = [p + UP * h0, q + UP * h1, q + o + UP * h1, p + o + UP * h0]; uv = [(ju, row / 8 + 0.004), (ju, row / 8 + 0.12), (ju + w / 2.288, row / 8 + 0.12), (ju + w / 2.288, row / 8 + 0.004)]
                for f, e, want in ((top, uv, UP), ([p + UP * h0, p, p + o, p + o + UP * h0], [(ju, row / 8 + 0.003)] * 4, -d), ([p + o + UP * h0, q + o + UP * h1, q + o, p + o], [(ju, row / 8 + 0.003)] * 4, side * k)): ok = (f[1] - f[0]).cross(f[2] - f[1]).dot(want) > 0; dark.face(f if ok else f[::-1], e if ok else e[::-1])
    def a_fall(a, way):                                               # how steeply the roof falls to one side of a ridge
        if abs(way.y) > 0.5: name = "great" if abs(a.z - g["ridge"]["z"]) < 0.2 else "main"; r = T[f"{name}-{'back' if way.y > 0 else 'front'}"]
        else: r = min((T[f"{k}-{'right' if way.x > 0 else 'left'}"] for k in ("garage", "study", "bedroom", "dormer")), key=lambda r: abs(r["ridge"]["x"] - a.x))
        k = r["axis"]; return abs((r["ridge"]["z"] - r["eave"]["z"]) / (r["ridge"][k] - r["eave"][k]))
    X0, X1, XM, XS = -8.179, 2.082, sd["x"] - OVER_RAKE, 6.858; top = lambda r: r["ridge"]["z"] + SKY
    ridge((XM - LIP, m["ridge"]["y"], top(m)), (X1 + LIP, m["ridge"]["y"], top(m))); ridge((X0 - LIP, sd["ridge"]["y"], top(sd)), (XM, sd["ridge"]["y"], top(sd))); ridge((XS + LIP, g["ridge"]["y"], top(g)), (1.865, g["ridge"]["y"], top(g)))
    for r, y0, y1 in ((gl, -3.378, 3.875 + LIP), (st, -1.549, reaches("great-front", top(st), SKY)), (bd, -1.092, reaches("main-front", top(bd), SKY)), (dm, -0.939, reaches("main-front", top(dm), SKY))): ridge((r["ridge"]["x"], y0 - LIP, top(r)), (r["ridge"]["x"], y1, top(r)))

    # ------------------------------------------------ white boards
    def strip(s, a, b, d0, d1, e0, e1, n, c=0.003):
        """A board along a sloping edge. d: how far below the edge, straight down across the slope. e: how far out, along n."""
        a, b, n = Vector(a), Vector(b), Vector(n); L = (b - a).length; d = (b - a) / L; dn = d.cross(n); dn = dn if dn.z < 0 else -dn; s.block((0, d0, e0), (L, d1, e1), lambda p: a + d * p.x + dn * p.y + n * p.z, chamfer=c, size=S)
    def gable(name, y, out, x0, x1, deep=0.155, cover=0.24):
        """The two sloping boards of a gable, the thin lip on them, and the vented underside. x0, x1: where its eaves end."""
        r = T[f"{name}-left"]; x = r["ridge"]["x"]; z = top(r); nn = (0, out, 0)
        for xe, k in ((x0, "left"), (x1, "right")): a, b = (xe, y, slope(f"{name}-{k}", xe, SKY)), (x, y, z); strip(white, a, b, 0.004, deep + 0.03, 0, 0.018, nn); strip(white, a, b, 0.0, 0.065, 0.018, 0.034, nn); strip(tin, a, b, -0.002, 0.012, 0.034, 0.040, nn, c=0.001)
    gable("garage", -3.378, -1, -12.409, -5.064); gable("garage", 3.875, 1, -12.409, X0); gable("study", -1.549, -1, 2.769, 6.902); gable("bedroom", -1.092, -1, -5.807, -1.406); gable("dormer", -0.939, -1, -1.134, 1.134)
    def rake(name, x, out, v0, v1):
        a, b = (x, v0, slope(name, v0, SKY)), (x, v1, slope(name, v1, SKY)); nn = (out, 0, 0); strip(white, a, b, 0.004, 0.165, 0, 0.018, nn); strip(white, a, b, 0.0, 0.055, 0.018, 0.032, nn); strip(tin, a, b, -0.002, 0.012, 0.032, 0.038, nn, c=0.001)
    E0, E1, G0 = m["eave"]["y"] - OVER_EAVE, 8.169, g["eave"]["y"] - OVER_EAVE
    rake("main-front", X1, 1, E0, m["ridge"]["y"]); rake("main-back", X1, 1, E1, m["ridge"]["y"]); rake("main-front", XM, -1, E0, m["ridge"]["y"]); rake("main-back", X0, -1, E1, sd["ridge"]["y"]); rake("side-front", X0, -1, reaches_y(gl, X0), sd["ridge"]["y"])
    rake("great-front", XS, 1, G0, g["ridge"]["y"]); rake("great-back", XS, 1, E1, g["ridge"]["y"]); rake("side-front", -5.32, 1, sd["eave"]["y"] + 0.036, -0.892); rake("main-back", XM, -1, sd["ridge"]["y"] - 0.0, m["ridge"]["y"])
    rake("great-front", -1.822, -1, G0, -0.875)

    # ------------------------------------------------ eaves: a fascia, and a level vented soffit back to the wall
    def eave(axis, at, wall_, a0, a1, z, vented=True, h=0.15, fascia=True):
        """axis: which way it looks. at, wall_: places of the edge and the wall. a0, a1: from and to along it. z: the top of the edge."""
        way = 1 if at > wall_ else -1; put = lambda a, v, w: (a, v, w) if axis == "y" else (v, a, w); nn = (0, way, 0) if axis == "y" else (way, 0, 0); b = z - h
        if fascia: strip(white, put(a0, at, z), put(a1, at, z), 0.004, h + 0.022, 0, 0.018, nn); strip(tin, put(a0, at, z), put(a1, at, z), -0.002, 0.014, 0.018, 0.026, nn, c=0.001)
        q = [put(a0, at, b), put(a1, at, b), put(a1, wall_, b), put(a0, wall_, b)]; ok = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[1])).z < 0; q = q if ok else q[::-1]; (soft if vented else white).face(q, [((p[0], p[1]) if axis == "y" else (p[1], p[0])) for p in [(p[0] / K_, p[1] / K_) for p in q]])
        for a in (a0, a1):                                           # its open ends
            for flip in (1, -1): f = [put(a, at, b), put(a, wall_, b), put(a, wall_, b + abs(at - wall_) * 0.6), put(a, at, b + 0.01)][::flip]; white.face([Vector(p) + Vector(put(flip * 0.001, 0, 0)) for p in f], [(0, 0), (0.5, 0), (0.5, 0.4), (0, 0.1)])
    zm, zg, zb = slope("main-front", E0, SKY), slope("great-front", G0, SKY), slope("great-back", E1, SKY)
    for a0, a1 in ((XM, -5.807), (-1.406, -1.134), (1.134, X1)): eave("y", E0, 0.0, a0, a1, zm)
    eave("y", E0, 0.0, -1.79, -1.10, zm, fascia=False); eave("y", E0, 0.0, 0.84, 1.14, zm, fascia=False); eave("y", E1, 7.882, X0, X1, slope("main-back", E1, SKY)); eave("y", E1, 7.882, 1.865, XS, zb); eave("y", G0, -1.329, 2.80, XS, zg); eave("y", G0, -0.82, 1.865, 2.80, zg); eave("y", G0, -1.285, -1.822, 1.87, zg)
    eave("x", -12.409, -12.123, -3.378, 3.875, slope("garage-left", -12.409, SKY)); eave("x", -5.064, -5.364, -3.378, -0.11, slope("garage-right", -5.064, SKY))
    for name, w0, w1, x0, x1, y in (("bedroom", -5.521, -1.748, -5.807, -1.406, -1.092), ("dormer", -0.845, 0.846, -1.134, 1.134, -0.939)):
        for xe, w, k in ((x0, w0, "left"), (x1, w1, "right")): eave("x", xe, w, y, E0 + 0.02, slope(f"{name}-{k}", xe, SKY))

    # ------------------------------------------------ the strip of shingles across the foot of a gable
    def foot(x0, x1, wall_, reach, z):
        rise = 7 / 12; cut = 0.30; y = wall_ - reach;      # cut: at the back it ends under the gable roof
        L = math.hypot(reach, reach * rise); u = Vector((0, 1, rise)).normalized(); F = Frame((0, y, z), (1, 0, 0), u); shingles(dark, Region(np.zeros((0, 3, 3)), F, more=[[(x0 - 0.02, -LIP), (x1 + 0.02, -LIP), (x1 - cut, L), (x0 + cut, L)]]), STEP, THICK, rnd, start=-LIP)
        eave("y", y, wall_, x0, x1, z, h=0.135); white.face([(x0, y, z - 0.001), (x1, y, z - 0.001), (x1 - cut, wall_, z - 0.001 + reach * rise), (x0 + cut, wall_, z - 0.001 + reach * rise)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        tin.block((x0 + 0.42, wall_ - 0.024, z + reach * rise - 0.02), (x1 - 0.42, wall_, z + reach * rise + 0.045), chamfer=0.002, size=(1, 1))      # ends under the gable roof, not above it
    foot(-12.409, -5.064, -3.158, 0.33, 2.405); foot(-5.807, -1.406, -0.872, 0.32, 5.06)

    # ------------------------------------------------ flashing beside the walls
    def flash(p, q, up, out):
        p, q, up, out = Vector(p), Vector(q), Vector(up), Vector(out)
        for a, b, w in ((up, Vector(), out), (Vector(), out, up)): f = [p + b, q + b, q + a + b * 0, p + a + b * 0] if a.length else [p, q, q + out, p + out]; ok = (f[1] - f[0]).cross(f[2] - f[1]).dot(w) > 0; tin.face(f if ok else f[::-1], [(0, 0), (1, 0), (1, 0.2), (0, 0.2)])
    Gf, Gb, Sf = (lambda y: slope("great-front", y, SKY) + 0.013), (lambda y: slope("great-back", y, SKY) + 0.013), (lambda y: slope("side-front", y, SKY) + 0.013)
    flash((1.884, 0.0, Gf(0)), (1.884, g["ridge"]["y"], Gf(g["ridge"]["y"])), (0, 0, 0.05), (0.05, 0, 0)); flash((1.884, g["ridge"]["y"], Gb(g["ridge"]["y"])), (1.884, E1 - 0.03, Gb(E1 - 0.03)), (0, 0, 0.05), (0.05, 0, 0)); flash((-1.74, -0.022, Gf(-0.022)), (1.862, -0.022, Gf(-0.022)), (0, 0, 0.05), (0, -0.05, -0.026)); flash((-5.992, 0.6, Sf(0.6)), (-5.992, sd["ridge"]["y"], Sf(sd["ridge"]["y"])), (0, 0, 0.05), (-0.05, 0, 0))

    # ------------------------------------------------ gutters and downspouts
    P = [(0.0, 0.0), (0.0, -0.105), (0.085, -0.105), (0.094, -0.070), (0.110, -0.045), (0.122, -0.022), (0.124, 0.0), (0.114, 0.0), (0.114, -0.010), (0.112, -0.024), (0.084, -0.060), (0.076, -0.099), (0.006, -0.099), (0.006, 0.0)]
    o = 0.019; zl, zr = slope("garage-left", -12.409, SKY), slope("garage-right", -5.064, SKY)
    for a, b in (((2.76, G0 - o, zg - 0.018), (-1.84, G0 - o, zg - 0.018)), ((X0, E1 + o, zm - 0.018), (X1, E1 + o, zm - 0.018)), ((2.11, E1 + o, zb - 0.018), (XS, E1 + o, zb - 0.018)), ((-12.409 - o, -3.39, zl - 0.018), (-12.409 - o, 3.875, zl - 0.018)), ((-5.064 + o, -0.90, zr - 0.018), (-5.064 + o, -3.39, zr - 0.018)), ((X1, E0 - o, zm - 0.018), (1.15, E0 - o, zm - 0.018))): sweep("gutter", P, [a, b], TRIM, **OUT)
    def pipe(s, a, b, w=0.075, d=0.055):
        a, b = Vector(a), Vector(b); L = (b - a).length; z_ = (b - a) / L; x = Vector((1, 0, 0)) if abs(z_.x) < 0.9 else Vector((0, 1, 0)); y = z_.cross(x).normalized(); x = y.cross(z_); s.block((-w / 2, -d / 2, 0), (w / 2, d / 2, L), lambda p: a + x * p.x + y * p.y + z_ * p.z, chamfer=0.008, size=S if s is white else (2.048, 1.024))
    def spout(s, pts):
        pts = [Vector(p) for p in pts]
        for i, (a, b) in enumerate(zip(pts, pts[1:])): d = (b - a).normalized() * 0.018; pipe(s, a - (d if i else d * 0), b + (d if i < len(pts) - 2 else d * 0))      # the pieces of a bend overlap
    spout(white, [(-1.79, G0 - 0.08, zg - 0.12), (-1.79, G0 - 0.07, zg - 0.20), (-1.81, -1.335, zg - 0.36), (-1.81, -1.315, zg - 0.44), (-1.81, -1.315, -0.10), (-1.84, -1.36, -0.18), (-1.84, -1.38, -0.42), (-1.88, -1.52, -0.49)])
    spout(tan, [(-5.0, -3.30, zr - 0.12), (-5.0, -3.28, zr - 0.20), (-5.31, -3.06, zr - 0.36), (-5.318, -3.05, zr - 0.44), (-5.318, -3.05, -0.36), (-5.25, -3.08, -0.44), (-5.10, -3.16, -0.47)])
    spout(tan, [(XS - 0.05, E1 + 0.07, zb - 0.12), (XS - 0.05, E1 + 0.06, zb - 0.2), (6.69, 7.80, zb - 0.45), (6.69, 7.80, zb - 0.55), (6.69, 7.80, -2.55), (6.78, 7.83, -2.62)])
    spout(tan, [(X0 + 0.05, E1 + 0.07, zm - 0.12), (X0 + 0.05, E1 + 0.06, zm - 0.2), (-8.012, 7.80, zm - 0.45), (-8.012, 7.80, zm - 0.55), (-8.012, 7.80, -2.30), (-8.12, 7.84, -2.38)])
    spout(tan, [(-12.47, -3.05, zl - 0.12), (-12.45, -3.05, zl - 0.2), (-12.178, -3.05, zl - 0.38), (-12.168, -3.05, zl - 0.46), (-12.168, -3.05, -0.42), (-12.26, -3.08, -0.50)])
    spout(tan, [(XS - 0.06, G0 + 0.12, zg - 0.16), (6.70, -1.26, zg - 0.36), (6.694, -1.245, zg - 0.44), (6.694, -1.245, -0.60), (6.80, -1.27, -0.68)])
    spout(tan, [(1.98, E0 - 0.08, zm - 0.12), (1.98, E0 - 0.06, zm - 0.2), (1.915, 0.05, zm - 0.42), (1.915, 0.06, zm - 0.5), (1.915, 0.06, Gf(0.06) + 0.09), (1.99, -0.08, Gf(-0.08) + 0.05)])

    dark.make("roof", DARK, flat=True, density=0.5, **OUT); white.make("trim-roof", TRIM, density=0.8, **OUT); soft.make("soffits", SOFFIT, density=0.8, **OUT); tan.make("downspouts", SIDING, density=0.7, **OUT); tin.make("flashing", METAL, role="dynamic")


RAKES = {0: ((2.082, 1), (-8.179, -1), (-6.19, -1), (6.858, 1), (-5.32, 1), (-1.822, -1)), 1: ((-3.378, -1), (3.875, 1), (-1.549, -1), (-1.092, -1), (-0.939, -1))}


def reaches_y(gable, x):
    """Where the long slope beside the garage comes out of the garage roof at its left edge."""
    z = gable["eave"]["z"] + (gable["ridge"]["z"] - gable["eave"]["z"]) * (x - gable["eave"]["x"]) / (gable["ridge"]["x"] - gable["eave"]["x"]); z = min(z, slope("garage-right", x)); return reaches("side-front", z)


def planes(R, n):
    """The tops of the roofs, one group of triangles for every plane."""
    d = (R.mean(1) * n).sum(1); groups = []
    for i in np.nonzero(n[:, 2] > 0.2)[0]:
        for q in groups:
            if n[q[0]] @ n[i] > 0.9999 and abs(d[q[0]] - d[i]) < 0.012: q.append(i); break
        else: groups.append([i])
    return [R[q] for q in groups]
