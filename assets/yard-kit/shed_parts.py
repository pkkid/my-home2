"""Doors, window, shutters, flower boxes, ramp, and base of the garden shed. Same axes as shed.py, except that window, shutter, and box have their
origin on the wall line, where they hang."""
from shed import *
from green import *
BLACK = "metal-black-powder"


# ---------------------------------------------------------------- doors

PANELS = [(0.107, 0.383), (0.456, 0.738), (0.805, 0.922)]                # bottom and top of the three rows, as shares of the height


def skin(name, w, z0, z1, y, out, cols):
    """One face of a pressed steel door: flat, with six raised panels in sunk frames. x from 0 to w. out: -1 looks to -y."""
    H = z1 - z0; V, F = [], []; rows = [(z0 + a * H, z0 + b * H) for a, b in PANELS]; xs = sorted({0, w, *[c for p in cols for c in p]}); zs = sorted({z0, z1, *[c for p in rows for c in p]})
    put = lambda x, d, z: (V.append((x, y - out * d, z)), len(V) - 1)[1]; quad = lambda q: F.append(tuple(q) if out < 0 else tuple(q[::-1])); grid = {(i, j): put(x, 0, z) for i, x in enumerate(xs) for j, z in enumerate(zs)}
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            c = [grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]]
            if (xs[i], xs[i + 1]) not in cols or (zs[j], zs[j + 1]) not in rows: quad(c); continue
            for g, d in ((0.0025, 0.0012), (0.0080, 0.0090), (0.0105, 0.0105), (0.0150, 0.0105), (0.0175, 0.0096), (0.0420, 0.0022), (0.0450, 0.0014)):
                n = [put(x, d, z) for x, z in ((xs[i] + g, zs[j] + g), (xs[i + 1] - g, zs[j] + g), (xs[i + 1] - g, zs[j + 1] - g), (xs[i] + g, zs[j + 1] - g))]
                for k in range(4): quad([c[k], c[(k + 1) % 4], n[(k + 1) % 4], n[k]])
                c = n
            quad(c)
    return mesh_from(name, V, F, TRIM, role="dynamic", angle=22, hard=True)


def tee(z, e):
    """A black T hinge, pin at the origin's line. e: +1 leaf toward +x. Returns (what stays on the casing, what turns with the leaf)."""
    s = lambda p: [(e * x, q) for x, q in p]; y = 0.003                      # the casing stands 3 mm behind the pin, the leaf 6 mm
    fixed = prism("plate", [(b, a) for a, b in s([(-0.034, z - 0.052), (-0.004, z - 0.052), (-0.004, z + 0.052), (-0.034, z + 0.052)])], 0.0012, 0.0034, "y", BLACK, 0.0006, 1); strap = prism("strap", [(b, a) for a, b in s([(0.004, z - 0.026), (0.030, z - 0.024), (0.118, z - 0.0085), (0.130, z - 0.006), (0.134, z), (0.130, z + 0.006), (0.118, z + 0.0085), (0.030, z + 0.024), (0.004, z + 0.026)])], 0.0035, 0.0064, "y", BLACK, 0.0006, 1, "dynamic")
    A, B = [fixed], [strap]
    for k in range(5):
        a = z - 0.040 + k * 0.016; o = pipe("barrel", [(0, 0, a + 0.0004), (0, 0, a + 0.0156)], 0.0048, BLACK, 12, "dynamic" if k % 2 else "shell"); (B if k % 2 else A).append(o)
    A += [pipe("pin", [(0, 0, z - 0.0425), (0, 0, z + 0.0425)], 0.0033, BLACK, 10)] + [lathe("cap", [(0, 0.0445), (0.0035, 0.0438), (0.0044, 0.0415), (0, 0.0400)], BLACK, segments=12)]; shift(A[-1], (0, 0, z)); A += [shift(box("web", (min(0, -e * 0.006), 0.0012, z + a), (max(0, -e * 0.006), 0.0034, z + b), BLACK, bevel=0), (0, 0, 0)) for a, b in ((-0.040, -0.025), (-0.008, 0.007), (0.024, 0.039))]
    for x, q in ((-0.019, -0.038), (-0.019, 0.0), (-0.019, 0.038)): A.append(bolt((e * x, 0.0014, z + q), (0, -1, 0), 0.0048, BLACK, False, False))
    for x, q in ((0.026, 0.011), (0.026, -0.011), (0.066, 0.0), (0.108, 0.0)): B.append(bolt((e * x, 0.0037, z + q), (0, -1, 0), 0.0045, BLACK, False, False, "dynamic"))
    return A, B


def door(left):
    """One leaf in its closed place, pin at x = DOOR[0] or DOOR[1]. The outside face stands 34 mm in front of the wall line."""
    a, b, top_ = DOOR; mid = (a + b) / 2; e = 1 if left else -1; px, py = (a if left else b), -D / 2 - 0.040; w = mid - 0.0018 - (a + 0.0025); z0, z1 = 0.004, top_ - 0.0035; T = 0.035; f, k = 0.006, 0.006 + T; H = z1 - z0; name = "shed-door-left" if left else "shed-door-right"
    cols = [(0.115 * w, 0.405 * w), (0.575 * w, 0.865 * w)] if left else [(0.135 * w, 0.425 * w), (0.595 * w, 0.885 * w)]; P = [skin("front", w, z0, z1, f, -1, cols), skin("back", w, z0, z1, k, 1, cols)]
    edge = lambda q, x: (V.extend(q), F.append((0 + x, 1 + x, 2 + x, 3 + x))); V, F = [], []
    for i, q in enumerate(([(0, f, z0), (0, f, z1), (0, k, z1), (0, k, z0)], [(w, f, z0), (w, k, z0), (w, k, z1), (w, f, z1)], [(0, f, z1), (w, f, z1), (w, k, z1), (0, k, z1)], [(0, f, z0), (0, k, z0), (w, k, z0), (w, f, z0)])): edge(q, 4 * i)
    P.append(mesh_from("edges", V, F, TRIM, role="dynamic")); shift(P[0]); [shift(o, (0.0025 if left else -0.0025 - w, 0, 0)) for o in P]; P.append(box("brush", (e * (0.0025 + w + 0.0019), f + 0.010, z0 + 0.002), (e * (0.0025 + w - 0.001), k - 0.010, z1 - 0.002), "rubber-black", bevel=0, role="dynamic"))
    P.append(box("sweep", (e * 0.004, k - 0.0002, z0 - 0.002), (e * (w + 0.0005), k + 0.0045, z0 + 0.030), "rubber-black", bevel=0.001, role="dynamic")); A, hx = [], e * (0.0025 + w)
    for q in (0.967, 0.42, 0.045): s, t = tee(z0 + q * H, e); A += s; P += t
    if left:                                                                 # slide bolt outside, drawn back so that each leaf opens alone, and two flush bolts inside
        z = 1.00; P += [box("bolt-plate", (hx - 0.150, f - 0.0025, z - 0.019), (hx - 0.002, f + 0.0002, z + 0.019), BLACK, bevel=0.0008, role="dynamic"), pipe("bolt-rod", [(hx - 0.142, f - 0.0095, z), (hx - 0.003, f - 0.0095, z)], 0.0058, BLACK, 14, "dynamic")]
        for x in (0.030, 0.080, 0.128): P.append(prism("bolt-loop", [(z - 0.0125, hx - x), (z - 0.0125, hx - x - 0.014), (z + 0.0125, hx - x - 0.014), (z + 0.0125, hx - x)], f - 0.0175, f - 0.002, "y", BLACK, 0.004, 2, "dynamic"))
        P += [pipe("bolt-grip", [(hx - 0.062, f - 0.012, z), (hx - 0.062, f - 0.030, z)], 0.0042, BLACK, 10, "dynamic"), shift(lathe("grip", [(0, 0.008), (0.004, 0.0075), (0.0062, 0.004), (0.0055, 0), (0.003, -0.002), (0, -0.002)], BLACK, segments=14, role="dynamic"), (hx - 0.062, f - 0.030, z), Matrix.Rotation(math.pi / 2, 4, "X"))]
        P += [bolt((hx - x, f - 0.0024, z + q), (0, -1, 0), 0.0038, BLACK, False, False, "dynamic") for x in (0.010, 0.055, 0.104, 0.146) for q in (-0.0145, 0.0145)]
        for z, d in ((z1 - 0.11, 1), (z0 + 0.13, -1)): P += [box("latch", (hx - 0.052, k - 0.0002, z - 0.045), (hx - 0.026, k + 0.0022, z + 0.045), "steel-brushed", bevel=0.0007, role="dynamic"), pipe("latch-rod", [(hx - 0.039, k + 0.0075, z - 0.040 * d), (hx - 0.039, k + 0.0075, z + 0.052 * d)], 0.0045, "steel-brushed", 12, "dynamic"), pipe("latch-grip", [(hx - 0.039, k + 0.010, z - 0.012 * d), (hx - 0.039, k + 0.022, z - 0.012 * d)], 0.0038, "steel-brushed", 10, "dynamic")] + [box("latch-loop", (hx - 0.049, k + 0.001, z + q - 0.006), (hx - 0.029, k + 0.0135, z + q + 0.006), "steel-brushed", bevel=0.003, role="dynamic") for q in (-0.030, 0.030)]
    else:                                                                    # keeper of the slide bolt, an oval turn knob outside, a T handle inside
        z = 1.00; P += [box("keeper", (hx + 0.003, f - 0.0025, z - 0.019), (hx + 0.036, f + 0.0002, z + 0.019), BLACK, bevel=0.0008, role="dynamic"), prism("keeper-loop", [(z - 0.0125, hx + 0.012), (z - 0.0125, hx + 0.027), (z + 0.0125, hx + 0.027), (z + 0.0125, hx + 0.012)], f - 0.0175, f - 0.002, "y", BLACK, 0.004, 2, "dynamic")] + [bolt((hx + x, f - 0.0024, z + q), (0, -1, 0), 0.0038, BLACK, False, False, "dynamic") for x in (0.008, 0.031) for q in (-0.0145, 0.0145)]
        z = 0.835; x = hx + 0.062; rose = lathe("rose", [(0, 0.0065), (0.014, 0.0062), (0.0225, 0.0045), (0.0245, 0.0018), (0.0245, 0)], BLACK, segments=28, role="dynamic"); shift(rose, (x, f, z), Matrix.Rotation(math.pi / 2, 4, "X")); neck = pipe("neck", [(x, f - 0.004, z), (x, f - 0.030, z)], 0.0078, BLACK, 14, "dynamic")
        knob = oval("knob", [(x, f - q, z) for q in (0.024, 0.0262, 0.031, 0.037, 0.0425, 0.0465, 0.0480)], [(0.030, 0.016), (0.044, 0.023), (0.054, 0.029), (0.056, 0.030), (0.050, 0.026), (0.034, 0.017), (0.012, 0.006)], X, 24, 2.0, BLACK); P += [rose, neck, knob]
        rose = lathe("rose", [(0, 0.0065), (0.014, 0.0062), (0.0225, 0.0045), (0.0245, 0.0018), (0.0245, 0)], BLACK, segments=28, role="dynamic"); shift(rose, (x, k, z), Matrix.Rotation(-math.pi / 2, 4, "X")); P += [rose, pipe("neck", [(x, k + 0.004, z), (x, k + 0.030, z)], 0.0060, BLACK, 12, "dynamic"), pipe("handle", round_corners([(x - 0.010, k + 0.030, z), (x + 0.075, k + 0.033, z), (x + 0.092, k + 0.026, z)], 0.02), [0.0078, 0.0078, 0.0072, 0.0070, 0.0068, 0.0066, 0.0060], BLACK, 12, "dynamic")]
    leaf = fuse(name, P); leaf["role"] = "dynamic"; leaf.location = (px, py, 0); still = fuse(name + "-plates", A); shift(still, (px, py, 0)); return leaf


# ---------------------------------------------------------------- window

def window():
    """White vinyl window with its casing, seen from both sides. Origin: middle of the underside of the casing, on the wall line."""
    w, h, c = 0.74, WZ[1] - WZ[0], WC; x, z0, z1 = w / 2 - c, c, h - c; P = []; B = lambda n, a, b, bevel=0.002: P.append(box(n, a, b, TRIM, bevel=bevel))
    B("side", (-w / 2, -0.030, c), (-x, 0.014, h - c), 0.003); B("side", (x, -0.030, c), (w / 2, 0.014, h - c), 0.003); B("head", (-w / 2, -0.0305, h - c + 0.0006), (w / 2, 0.014, h), 0.003); B("foot", (-w / 2, -0.0305, 0), (w / 2, 0.014, c - 0.0006), 0.003); B("sill", (-x - 0.012, -0.040, c - 0.010), (x + 0.012, -0.0302, c + 0.002), 0.002)
    for s in (-1, 1): B("jamb", (s * x, -0.0295, z0), (s * (x - 0.018), 0.085, z1)); B("track", (s * (x - 0.018), 0.0165, z0 + 0.018), (s * (x - 0.024), 0.0215, z1 - 0.018), 0.001); B("fin", (s * x, 0.085, z0 - 0.02), (s * (x - 0.006), 0.119, z1 + 0.02), 0.001)
    B("jamb", (-x + 0.018, -0.0295, z1 - 0.018), (x - 0.018, 0.085, z1)); B("jamb", (-x + 0.018, -0.0295, z0), (x - 0.018, 0.085, z0 + 0.018)); m = (z0 + z1) / 2; G = []; xi = x - 0.0195
    for lo, hi, y in ((m - 0.014, z1 - 0.0185, -0.012), (z0 + 0.0185, m + 0.014, 0.024)):         # the upper sash is the outer one
        t = 0.028; r = 0.030
        for s in (-1, 1): B("stile", (s * xi, y, lo), (s * (xi - r), y + t, hi)); B("bead", (s * (xi - r), y + 0.006, lo + r), (s * (xi - r - 0.006), y + t - 0.006, hi - r), 0.0015)
        for a, b in ((lo, lo + r), (hi - r, hi)): B("rail", (-xi + r - 0.0005, y + 0.0004, a), (xi - r + 0.0005, y + t - 0.0004, b))
        for a, b in ((lo + r, lo + r + 0.006), (hi - r - 0.006, hi - r)): B("bead", (-xi + r + 0.005, y + 0.0063, a), (xi - r - 0.005, y + t - 0.0063, b), 0.0015)
        g0, g1, gx = lo + r + 0.003, hi - r - 0.003, xi - r - 0.003; B("grid", (-0.0085, y + 0.0115, g0), (0.0085, y + 0.0165, g1), 0.0015); B("grid", (-gx, y + 0.0118, (g0 + g1) / 2 - 0.0085), (gx, y + 0.0162, (g0 + g1) / 2 + 0.0085), 0.0015)
        for q in (0.0082, 0.0198): G.append(mesh_from("pane", [(-gx, y + q, g0), (gx, y + q, g0), (gx, y + q, g1), (-gx, y + q, g1)], [(0, 1, 2, 3)] if q < 0.014 else [(3, 2, 1, 0)], "glass-clear", role="glass"))
    P += [box("lock", (-0.026, 0.026, m + 0.0135), (0.026, 0.050, m + 0.0165), TRIM, bevel=0.001), oval("cam", [(0, 0.038, m + q) for q in (0.016, 0.019, 0.026, 0.030)], [(0.024, 0.016), (0.026, 0.018), (0.022, 0.014), (0.010, 0.006)], X, 16, 2, TRIM), box("lever", (0, 0.034, m + 0.021), (0.036, 0.042, m + 0.027), TRIM, bevel=0.002)]
    fuse("shed-window", P); g = fuse("shed-window-glass", G); g["role"] = "glass"


def shutter():
    """Black vinyl shutter: two fields of fixed slats, the upper one under an arch, a solid rail between them. Origin: middle of its foot on the wall line."""
    w, h, t = 0.21, 0.68, 0.028; M = "plastic-black-satin"; x = w / 2; s = 0.030; y0 = 0.0; P = []; rail = lambda a, b, d=0.0: P.append(box("rail", (-x + s, -t + d, a), (x - s, y0, b), M, bevel=0.002)); mid = 0.312
    for e in (-1, 1): P.append(box("stile", (e * x, -t, 0), (e * (x - s), y0, h), M, bevel=0.003))
    rail(0.0005, 0.055); rail(mid, mid + 0.040); r = x - s; N = 12; arch = [(-r, h - 0.0005), (r, h - 0.0005)] + [(r * math.cos(math.pi * i / N), h - 0.062 + 0.030 * math.sin(math.pi * i / N)) for i in range(N + 1)]; P.append(prism("arch", [(q, p) for p, q in arch], -t, y0, "y", M, 0.002, 1)); back = box("back", (-r - 0.004, -0.007, 0.04), (r + 0.004, -0.004, h - 0.03), M, bevel=0); P.append(back)
    for a, b in ((0.055, mid), (mid + 0.040, h - 0.030)):
        n = round((b - a) / 0.0262); q = (b - a) / n
        for k in range(n): z = a + k * q; P.append(prism("slat", [(-0.0265, z - 0.004), (-0.0245, z - 0.0055), (-0.0065, z + q - 0.002), (-0.0065, z + q + 0.003)], -r - 0.002, r + 0.002, "x", M, 0.0008, 1))
    P += [bolt((e * (x - s / 2), -t + 0.0004, z), (0, -1, 0), 0.0042, M, False, False) for e in (-1, 1) for z in (0.062, h - 0.062)]; fuse("shutter", P)


# ---------------------------------------------------------------- flower box

def flower_box(seed):
    """Cream window box with a wavy front edge, narrower below, filled with soil and spring flowers. Origin: middle of its underside on the wall line."""
    L, dp, h, t = 0.62, 0.150, 0.160, 0.006; n = 28; M = "plastic-ivory-gloss"; wave = lambda u: h - 0.004 - 0.010 * (0.5 + 0.5 * math.cos(math.pi * max(-1, min(1, u / 0.62)) * 1.0)) + 0.012 * math.exp(-((abs(u) - 0.86) / 0.10) ** 2)
    V, F = [], []
    def ring(k, z, inside): # k 0 foot .. 1 rim
        g = 0.022 * (1 - k); lx, y1, y0 = L / 2 - g * 0.8 - inside, -dp + g + inside, -0.002 - inside; r = 0.012; q = []; front = [(-lx + r + (2 * lx - 2 * r) * i / n, y1) for i in range(n + 1)]
        for x, y in front: q.append((x, y, z(x / (L / 2))))
        for a in (-60, -30, 0): q.append((lx - r + r * math.cos(math.radians(a)), y1 + r + r * math.sin(math.radians(a)), z(1)))
        q.append((lx, y0, z(1))); q.append((-lx, y0, z(1)))
        for a in (180, 210, 240): q.append((-lx + r + r * math.cos(math.radians(a)), y1 + r + r * math.sin(math.radians(a)), z(1)))
        return q
    rings = [ring(0, lambda u: 0.003, 0.004), ring(0, lambda u: 0.0, 0.007), ring(0, lambda u: 0.0045, 0)][1:]; rings = [rings[0], rings[1]] + [ring(k, lambda u, k=k: 0.0045 + (wave(u) - 0.016 - 0.0045) * k, 0) for k in (0.5, 1.0)]
    rim = lambda d, i: ring(1.0, lambda u: wave(u) + d, i); rings += [rim(-0.0155, -0.005), rim(-0.002, -0.006), rim(0.0, -0.004), rim(0.0, 0.004), rim(-0.002, 0.006), ring(0.86, lambda u: 0.118, 0.006)]
    m = len(rings[0])
    for q in rings: V += q
    for j in range(len(rings) - 1):
        for i in range(m): F.append((j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i))
    F.append(tuple(range(m))[::-1]); mesh_from("flower-box", V, F, M, role="shell", angle=40, fix=True)
    hx, y0, y1 = L / 2 - 0.007, -dp + 0.008, -0.004; nx, ny = 34, 8; V, F = [], []
    for j in range(ny + 1):
        for i in range(nx + 1): x, y = -hx + 2 * hx * i / nx, y0 + (y1 - y0) * j / ny; V.append((x, y, 0.128 + 0.006 * noise.noise(Vector((x * 22, y * 22, seed))) + 0.004 * noise.noise(Vector((x * 70, y * 70, seed)))))
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]; soil = mesh_from("flower-box-soil", V, F, "soil-potting", role="shell", angle=80); world_uv(soil)
    r = random.Random(seed); P = Plant(tall=0.26, give=0.8); P.zero = 0.125; z = 0.126; f = (0, -1, 0)
    order = [("g", -0.02), ("d", -0.185), ("d", 0.165), ("p", -0.105), ("p", 0.075), ("p", -0.262), ("p", 0.250)] if seed % 2 else [("d", 0.02), ("g", -0.175), ("g", 0.195), ("p", -0.075), ("p", 0.110), ("d", -0.265)]
    for k, (what, x) in enumerate(order):
        s = r.randrange(9999); x += r.uniform(-.01, .01)
        if what == "g": geranium(P, (x, -0.060, z), 0.140, s, heads=3, leaves=26, front=f)
        elif what == "d": daisies(P, (x, -0.072, z), 0.108, s, heads=7, leaves=22, front=f)
        else: pansies(P, (x, -0.096, z), 0.082, s, heads=3, leaves=16, front=f, yellow=k % 2 == 0)
    for x in ((-0.225, -0.135, 0.02, 0.215) if seed % 2 else (-0.21, -0.02, 0.06, 0.24)): trailer(P, (x + r.uniform(-.015, .015), -0.120, z), Vector(f) + X * r.uniform(-.5, .5), r.uniform(.05, .15), r.randrange(999), over=0.038, n=11, size=r.uniform(.019, .025))
    for i, v in enumerate(P.V):                                              # nothing grows through the wall behind
        if v.y > -0.012: P.V[i] = Vector((v.x, -0.012 - 0.25 * min(v.y + 0.012, 0.03), v.z))
    P.done("flower-box-plants")


# ---------------------------------------------------------------- ramp and base

def ramp():
    """Eleven boards from the doorstep down to the lawn, on three stringers. Its foot sinks 4 cm into the grass."""
    x0, w, L = (DOOR[0] + DOOR[1]) / 2 - 0.80, 1.60, 1.10; M = "lumber-treated-tan"; y0 = -D / 2 - 0.046; za, zb = -0.006, GROUND + 0.012; an = math.atan2(za - zb, L); run = L / math.cos(an); P = []; R = Matrix.Translation((x0, y0, za)) @ Matrix.Rotation(an, 4, "X"); n = 11; b = (w - (n - 1) * 0.006) / n
    for i in range(n): o = lumber("board", (i * (b + 0.006), -run, -0.036), (i * (b + 0.006) + b, 0, 0), M, "y", 30 + i, 0.005, 2); shift(o, M=R); P.append(o)
    for i, x in enumerate((0.05, w / 2 - 0.019, w - 0.088)):
        zc = lambda y: za + (y - y0) * math.tan(an) - 0.0375; pts = [(y0 - 0.004, zc(y0) - 0.001), (y0 - 0.004, zc(y0) - 0.11), (y0 - 0.45, GROUND - 0.05), (y0 - L + 0.05, GROUND - 0.05), (y0 - L + 0.05, zc(y0 - L + 0.05) - 0.001)]
        P.append(wood(prism("stringer", pts, x0 + x, x0 + x + 0.038, "x", M, 0.003, 1), Y, 60 + i))
        for k in range(n):
            for y in (-0.05, -run * 0.52, -run + 0.10): xs = k * (b + 0.006) + b / 2
    for y in (-0.055, -run * 0.5, -run + 0.12):
        for k in range(n):
            for d in (-0.035, 0.035): o = lathe("screw", [(0, 0.0004), (0.0036, 0.0004), (0.0042, -0.0008)], "steel-galvanized", segments=8); shift(o, M=R @ Matrix.Translation((k * (b + 0.006) + b / 2 + d, y, 0))); P.append(o)
    fuse("shed-ramp", P)


def timber_frame(name, x0, x1, y0, y1, top_z, low, courses, seed, width=0.14, high=0.14, mat="timber-landscape-brown", longest=2.44):
    """A closed border of landscape timbers with half lap corners. x0..y1: outside. Straight runs are made of pieces up to `longest`, butted. low: how deep it goes into the ground."""
    P = []; r = random.Random(seed); gap = 0.0015
    for c in range(courses):
        zt = top_z - c * high; zb = zt - high + 0.001; zm = (zt + zb) / 2
        for side in range(4):
            along = "x" if side % 2 == 0 else "y"; lo, hi = (x0, x1) if along == "x" else (y0, y1); q = {0: y0, 2: y1 - width, 1: x1 - width, 3: x0}[side]; L = hi - lo; n = math.ceil(L / longest); cut_ = [lo]; first = longest * (1.0 if (c + side) % 2 == 0 else 0.55)
            while cut_[-1] + 0.4 < hi - 1e-6 and len(cut_) < 9: nxt = cut_[-1] + (first if len(cut_) == 1 else longest); cut_.append(hi if hi - nxt < 0.5 else nxt)
            if cut_[-1] < hi: cut_.append(hi)
            for a, b in zip(cut_, cut_[1:]):
                e0, e1 = a == lo, b == hi; top_half = along == "x"; jig = r.uniform(-0.002, 0.002)   # x pieces keep their upper half at the corners, y pieces their lower one
                prof = []; s = a + gap; t = b - gap; m0, m1 = s + width, t - width
                if top_half: prof = ([(s, zm + 0.0008), (m0, zm + 0.0008), (m0, zb)] if e0 else [(s, zb)]) + ([(m1, zb), (m1, zm + 0.0008), (t, zm + 0.0008)] if e1 else [(t, zb)]) + [(t, zt), (s, zt)]
                else: prof = [(s, zb), (t, zb)] + ([(t, zm - 0.0008), (m1, zm - 0.0008), (m1, zt)] if e1 else [(t, zt)]) + ([(m0, zt), (m0, zm - 0.0008), (s, zm - 0.0008)] if e0 else [(s, zt)])
                o = prism("timber", [(z, x) for x, z in prof] if along == "x" else prof, q + jig, q + width + jig, "y" if along == "x" else "x", mat, 0.007, 2); wood(o, X if along == "x" else Y, r.randrange(999)); P.append(o)
                if c == 0:
                    for u in ([s + width / 2] if e0 and top_half else [] if e0 else [s + 0.09]) + ([t - width / 2] if e1 and top_half else [] if e1 else [t - 0.09]): p = (u, q + width / 2, zt + 0.0002) if along == "x" else (q + width / 2, u, zt + 0.0002); P.append(shift(lathe("spike", [(0, 0.0012), (0.006, 0.0010), (0.0078, 0.0002), (0.0082, -0.001)], "steel-galvanized", segments=14), p))
    return fuse(name, P)


def bed(name, x0, x1, y0, y1, z, mat, seed, bump, step_=0.05, holes_=()):
    """Loose ground cover between timbers: gravel or wood chips, gently uneven, a little higher along the edges."""
    nx, ny = round((x1 - x0) / step_), round((y1 - y0) / step_); V, F = [], []
    for j in range(ny + 1):
        for i in range(nx + 1): x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny; V.append((x, y, z + bump * noise.noise(Vector((x * 2.1, y * 2.1, seed))) + bump * .45 * noise.noise(Vector((x * 8, y * 8, seed)))))
    for j in range(ny):
        for i in range(nx):
            cx, cy = x0 + (x1 - x0) * (i + .5) / nx, y0 + (y1 - y0) * (j + .5) / ny
            if not any(a < cx < b and c < cy < d for a, b, c, d in holes_): F.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
    o = mesh_from(name, V, F, mat, angle=80); world_uv(o); return o


def pebbles(name, count, mat, seed, size, spot, flat=0.6, chips=False):
    """Loose stones or wood chips lying on top of their bed, so that it has a real surface up close. spot: random -> (x, y, z) or None."""
    r = random.Random(seed); V, F, T = [], [], []; n = 0
    while n < count:
        p = spot(r)
        if p is None: continue
        n += 1; b = len(V); s = r.uniform(*size); w = r.uniform(0, TAU); M = Matrix.Translation(p) @ Matrix.Rotation(w, 4, "Z") @ Matrix.Rotation(r.uniform(-.35, .35), 4, "X") @ Matrix.Rotation(r.uniform(-.25, .25), 4, "Y"); du, dv = r.random(), r.random()
        if chips:                                                            # a split sliver: long, thin, ragged ends
            L, W_, h = s, s * r.uniform(.22, .5), r.uniform(.003, .008); q = [Vector((sx * L / 2 * r.uniform(.8, 1.1), sy * W_ / 2 * r.uniform(.6, 1.1), sz * h / 2)) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; fs = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        else:                                                                # a broken stone with flat faces
            m = 5; q = [Vector((math.cos(TAU * i / m + h) * s / 2 * k * r.uniform(.8, 1.15), math.sin(TAU * i / m + h) * s / 2 * k * r.uniform(.7, 1.0), z * s * flat)) for z, k, h in ((-.35, .9, 0), (.12, 1.0, .3), (.42, .55, .5)) for i in range(m)]; fs = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(2) for i in range(m)] + [tuple(2 * m + i for i in range(m))]
        V += [M @ v for v in q]; F += [tuple(b + i for i in f) for f in fs]; T += [[(q[i].x + du, q[i].y + q[i].z + dv) for i in f] for f in fs]
    return mesh_from(name, V, F, mat, T, angle=20)


def base():
    """Timber frame around the shed, filled with blue gray gravel, two pavers for the flower pot. More courses show at the woods end, where the ground falls."""
    gx, gy, t = W / 2 + 0.40 + 0.14, D / 2 + 0.40 + 0.14, 0.14; top_z = GROUND + 0.060; z = GROUND + 0.020; ix, iy = gx - t, gy - t
    timber_frame("shed-base-timbers", -gx, gx, -gy, gy, top_z, 0, 3, 7)
    bed("shed-base-gravel", -ix - .008, ix + .008, -iy - .008, iy + .008, z, "gravel-crushed-gray", 4, 0.009, 0.09, [(-W / 2 + .25, W / 2 - .25, -D / 2 + .25, D / 2 - .25)])
    def spot(r):
        x, y = r.uniform(-ix + .02, ix - .02), r.uniform(-iy + .02, iy - .02); inside = abs(x) < W / 2 - 0.02 and abs(y) < D / 2 - 0.02
        return None if inside or (y < 0 and DOOR[0] - .1 < x < DOOR[1] + .1) or (x > W / 2 and -1.05 < y < -.70) else (x, y, z + r.uniform(.002, .011))
    pebbles("shed-base-stones", 420, "gravel-crushed-gray", 5, (.014, .034), spot)
    fuse("shed-base-pavers", [box("paver", (W / 2 + 0.030 + 0.19 * k, -1.025, z - 0.03), (W / 2 + 0.216 + 0.19 * k, -0.725, z + 0.034), "concrete-block-gray", bevel=0.006) for k in (0, 1)])
