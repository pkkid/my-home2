"""The raised beds and what grows in them. Bed and plantings share one origin: the middle of the bed, on the ground."""
from green import *
W, D, H = 1.65, 1.0, 0.30; CUT = 0.080; SOIL = 0.243; PAINT = "metal-green-garden"


def soil_z(x, y): return SOIL + 0.014 * noise.noise(Vector((x * 3.1, y * 3.1, 1))) + 0.006 * noise.noise(Vector((x * 14, y * 14, 4)))


def bed():
    """Ribbed steel panels, flat corner pieces at 45 degrees with their screws, a folded edge on top, and soil."""
    P = []; rib = 0.013; prof = [(0.0, 0.0), (0.0, 0.012)]                   # (how far out, height): three ribs with sloped flanks, a flat band on top
    for k in range(3): z = 0.022 + k * 0.082; prof += [(0.0, z), (rib, z + 0.011), (rib, z + 0.036), (0.0, z + 0.047)]
    prof += [(0.0, H - 0.0012), (-0.0012, H), (-0.0120, H), (-0.0132, H - 0.0012), (-0.0132, H - 0.010), (-0.0120, H - 0.010), (-0.0120, H - 0.0022), (-0.0014, H - 0.0022)] + [(o - 0.0013, z) for o, z in prof[2:14][::-1]] + [(-0.0013, 0.0)]
    for side in range(4):
        L = (W if side % 2 == 0 else D) - 2 * CUT - 0.006; far = (D if side % 2 == 0 else W) / 2 - rib - 0.001; o = prism("panel", [(-(far + a), z) for a, z in prof], -L / 2, L / 2, "x", PAINT, 0.0009, 1); shift(o, M=Matrix.Rotation(side * math.pi / 2, 4, "Z")); P.append(o)
        for s in (-1, 1):
            for z in (0.098, 0.180, 0.287): b = bolt((0, 0, 0), (0, -1, 0), 0.0045, "steel-galvanized", False, True); shift(b, M=Matrix.Rotation(side * math.pi / 2, 4, "Z") @ Matrix.Translation((s * (L / 2 - 0.013), -far - (0 if z < .28 else 0), z))); P.append(b)
        c = [Vector((sx * W / 2, sy * D / 2, 0)) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))][side]; sx, sy = math.copysign(1, c.x), math.copysign(1, c.y); a, b = Vector((c.x - sx * CUT, c.y + 0, 0)), Vector((c.x, c.y - sy * CUT, 0))
        if side in (1, 3): a, b = b, a
        d = (b - a).normalized(); out = Vector((d.y, -d.x, 0)); q = 0.0012; e = 0.016; da, db = (Vector((-sx, 0, 0)), Vector((0, -sy, 0))) if side in (0, 2) else (Vector((0, -sy, 0)), Vector((-sx, 0, 0)))
        line = [a + da * e, a, b, b + db * e]; na, nb = Vector((0, sy, 0)) if side in (0, 2) else Vector((sx, 0, 0)), Vector((sx, 0, 0)) if side in (0, 2) else Vector((0, sy, 0)); norm = [na, (na + out).normalized(), (nb + out).normalized(), nb]
        loop = [p for p in line] + [p - n * q * 1.02 for p, n in list(zip(line, norm))[::-1]]; top_ = H + 0.0012; P.append(prism("corner", [(p.x, p.y) for p in loop], 0.0, top_, "z", PAINT, 0.0005, 1))
        P.append(prism("corner-lip", [((p - n * o).x, (p - n * o).y) for p, n, o in ((a, norm[1], 0), (b, norm[2], 0), (b, norm[2], 0.014), (a, norm[1], 0.014))], top_ - 0.0014, top_, "z", PAINT, 0.0004, 1))
    fuse("bed-metal", P); nx, ny = 58, 36; hx, hy = W / 2 - rib - 0.0035, D / 2 - rib - 0.0035; V = []; F = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -hx + 2 * hx * i / nx, -hy + 2 * hy * j / ny; over = abs(x) + abs(y) - (W / 2 + D / 2 - CUT - 0.006)
            if over > 0: x -= math.copysign(over / 2, x); y -= math.copysign(over / 2, y)
            V.append((x, y, soil_z(x, y) + 0.0035 * noise.noise(Vector((x * 45, y * 45, 8)))))
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]; o = mesh_from("bed-soil", V, F, "soil-potting", angle=80); world_uv(o)
    r = random.Random(17); S = material_spec("soil-potting")["size_m"][0]; uv = o.data.uv_layers["UVMap"].data    # irregular patches, each turned its own way, or the small picture repeats visibly
    seeds = [(r.uniform(-hx, hx), r.uniform(-hy, hy), r.uniform(0, TAU), r.random(), r.random()) for _ in range(260)]
    for p in o.data.polygons:
        c = p.center; w = 0.03 * noise.noise(Vector((c.x * 30, c.y * 30, 2))); _, _, t, du, dv = min(seeds, key=lambda q: (q[0] - c.x + w) ** 2 + (q[1] - c.y - w) ** 2); co, si = math.cos(t), math.sin(t)
        for l in p.loop_indices: v = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = ((v.x * co - v.y * si) / S + du, (v.x * si + v.y * co) / S + dv)
    r = random.Random(3); C = Plant(); C.zero = 9                             # crumbs and a few small stones on top
    V, F = [], []
    for i in range(240):
        x, y = r.uniform(-hx + .03, hx - .03), r.uniform(-hy + .03, hy - .03)
        if abs(x) + abs(y) > W / 2 + D / 2 - CUT - .06: continue
        s = r.uniform(.004, .011); b = len(V); w = r.uniform(0, 6); q = [Vector((math.cos(w + k * TAU / 5) * s * r.uniform(.8, 1.2), math.sin(w + k * TAU / 5) * s * r.uniform(.8, 1.2), 0)) for k in range(5)]; z = soil_z(x, y) - .001; V += [Vector((x, y, z)) + v for v in q] + [Vector((x, y, z + s * .7)) + v * .55 for v in q]; F += [(b + k, b + (k + 1) % 5, b + 5 + (k + 1) % 5, b + 5 + k) for k in range(5)] + [tuple(b + 5 + k for k in range(5))]
    o = mesh_from("bed-crumbs", V, F, "soil-potting", angle=40); world_uv(o)


# ------------------------------------------------------------------ vegetables

LETTUCE = curve_of([(0, .26), (.14, .32), (.38, .66), (.62, 1), (.82, .98), (.94, .70), (1, .34)])


def lettuce(P, base, R, seed, red=False, n=21):
    """A loose head: ruffled leaves, the outer ones lying open, the inner ones standing and closing."""
    r = random.Random(seed); base = Vector(base); P.phase = r.random(); P.zero = base.z; P.tall = 0.45
    for i in range(n):
        t = i / (n - 1); w = i * GOLD + r.uniform(-.2, .2); d = Vector((math.cos(w), math.sin(w), 0)); el = .30 + 1.12 * t ** .8 + r.uniform(-.08, .08); L = R * (1.10 - .42 * t) * r.uniform(.92, 1.08); f = d * math.cos(el) + UP * math.sin(el); up = UP * math.cos(el) - d * math.sin(el)
        P.leaf("leaf-lettuce-red" if red else "leaf-lettuce-green", base + d * R * .10 * (1 - t) + UP * (.004 + .012 * t), f, up, L, L * r.uniform(.92, 1.12), LETTUCE, r.randrange(999), nx=2, ny=9, fold=.26 + .28 * t, droop=.70 * (1 - t) - .50 * t, wave=.085 + .03 * (1 - t), ripples=r.uniform(3.0, 3.9), jag=.05, thick=.0008, follow=True, flutter=.35)


def onion(P, base, h, seed, tubes=5, r0=.0042, sides=5, steps=8):
    r = random.Random(seed); base = Vector(base); P.phase = r.random(); P.zero = base.z; P.tall = .5
    for i in range(tubes):
        w = r.uniform(0, TAU); d = Vector((math.cos(w), math.sin(w), 0)); L = h * r.uniform(.68, 1.05) * (1 if i else 1.08); lean = r.uniform(.05, .36) * (.4 if i == 0 else 1); q = r0 * r.uniform(.75, 1.0)
        P.stalk([base - UP * .01 + d * .001 * i, base + UP * L * .45 + d * L * lean * .15, base + UP * L * .95 + d * L * lean * .55, base + UP * L * r.uniform(.72, .98) + d * L * lean * 1.5], lambda t, q=q: q * (1 if t < .15 else 1 - .72 * ((t - .15) / .85) ** 1.6) * (1 - .8 * (t > .97)), 0, "leaf-onion-green", sides=sides, steps=steps, picture=((2, 2), r.randrange(4)))


def compound(P, mat, at, way, up, L, pairs, size, seed, outline=OVAL, wide=.62, tip=True, r=None, ny=4, stem="stem-green", spread=1.0, droop=.35):
    """A leaf made of pairs of leaflets along a stalk that bends down. Returns the end of its stalk."""
    r = random.Random(seed); at, d = Vector(at), Vector(way).normalized(); u = Vector(up); pts = [at, at + d * L * .5 + UP * L * .05, at + d * L - UP * L * droop * .6]; e, v = P.stalk(pts, .0010, .0006, stem, sides=3, steps=3, caps=False)
    for k in range(pairs):
        t = (k + 1) / (pairs + (.6 if tip else .2)); t = min(t, 1); p = (pts[0] * (1 - t) ** 2 + pts[1] * 2 * t * (1 - t) + pts[2] * t * t); s = d.cross(u).normalized()
        for g in (-1, 1): q = s * g * spread + d * .55; P.leaf(mat, p, q, u, size * r.uniform(.85, 1.1), size * wide, outline, r.randrange(999), ny=ny, fold=.18, droop=r.uniform(.2, .8))
    if tip: P.leaf(mat, e, v + UP * .1, u, size * 1.12, size * wide * 1.1, outline, r.randrange(999), ny=ny, fold=.18, droop=.4)
    return e


def pea(P, base, h, seed, net_y):
    """A vine up the net: a pair of broad stipules at each node, two pairs of leaflets, a curling tendril, white flowers, and the first pods."""
    r = random.Random(seed); base = Vector(base); P.phase = r.random(); P.zero = base.z; P.tall = 1.5; n = int(h / .066); line = [base]; x = base.x
    for i in range(1, n + 1): x += r.uniform(-.018, .018); line.append(Vector((x, base.y + (net_y - base.y) * min(1, i / 3) + (.008 if i % 2 else -.008), base.z + h * i / n)))
    P.stalk(spline(line, 2), .0022, .0011, "leaf-pea", sides=4, line=True)
    for i in range(1, n + 1):
        p = line[i]; w = (i % 2) * math.pi + r.uniform(-.75, .75) - math.pi / 2 * (1 if r.random() < .6 else -1) * .8; d = Vector((math.cos(w), math.sin(w), .35)).normalized(); g = min(1, .55 + .1 * (n - i)) * (.8 if i < 3 else 1); s = d.cross(UP).normalized()
        for q in (-1, 1): P.leaf("leaf-pea", p, d * .6 + s * q + UP * .25, UP + d * .3, .054 * g, .042 * g, curve_of([(0, .85), (.2, 1), (.6, .7), (.9, .25), (1, 0)]), r.randrange(999), ny=3, fold=.2, droop=.3)
        e = compound(P, "leaf-pea", p, d, UP + d * .2, .095 * g, 2, .060 * g, r.randrange(999), wide=.70, tip=False, ny=3)
        if i > 2: c = [e + (d * math.cos(a * .9) * (1 - a / 9) + UP * math.sin(a * .9) * (1 - a / 9)) * .010 + d * a * .005 for a in [k * 1.3 for k in range(6)]]; P.stalk([e] + c, .0005, .0003, sides=3, line=True, caps=False)
        if i in (n - 2, n - 3, n - 5) and r.random() < .85:                    # white flower: standard, two wings
            f = Vector((math.cos(w + 1.5), -abs(math.sin(w + 1.5)) - .4, 0)).normalized(); tip = p + f * .045 + UP * .03; P.stalk([p, p + UP * .03, tip], .0008, .0007, sides=3, steps=3); P.leaf("petal-daisy-white", tip, UP + f * .1, -f, .022, .032, FAN, r.randrange(999), ny=3, fold=-.25, droop=-.3, flutter=.5)
            for q in (-1, 1): P.leaf("petal-daisy-white", tip, f + UP * .2, f.cross(UP) * q, .014, .012, FAN, r.randrange(999), ny=2, fold=.3, flutter=.5)
            P.bead("leaf-pea", tip, f, [(-.004, .001), (0, .0032), (.004, .002)], 5)
        if 3 < i < n - 5 and r.random() < .40:                                # a pod, flat and slightly bent
            f = Vector((r.uniform(-.6, .6), -1, 0)).normalized(); q = p + f * .035 - UP * .005; P.stalk([p, p + f * .02 + UP * .015, q], .0009, .0009, sides=3, steps=3); L = r.uniform(.045, .065); P.stalk([q - UP * L * t + f * .006 * math.sin(3 * t) for t in [k / 7 for k in range(8)]], lambda t: .0058 * max(.12, math.sin(math.pi * (.06 + .88 * t))) ** .6, 0, "leaf-pea", sides=5, line=True)


def tomato(P, base, h, seed):
    """A young plant, set out a week or two ago, tied to its cane."""
    r = random.Random(seed); base = Vector(base); P.phase = r.random(); P.zero = base.z; P.tall = .8; top_, _ = P.stalk([base - UP * .01, base + UP * h * .5 + X * .010, base + UP * h], .0042, .0022, sides=6, steps=6); n = 8
    for i in range(n):
        t = .18 + .82 * i / (n - 1); w = i * GOLD + seed; d = Vector((math.cos(w), math.sin(w), .55 + .5 * t)); L = h * (.62 - .34 * abs(t - .45)) * r.uniform(.9, 1.1) * (.55 if i == n - 1 else 1); compound(P, "leaf-strawberry", base + UP * h * t, d, UP - d * .2, L, 3, L * .36, r.randrange(999), outline=teeth(LANCE, 3, .3), wide=.52, ny=5, droop=.75, spread=1.1)


def strawberry(P, base, R, seed, berries=3, flowers=2):
    r = random.Random(seed); base = Vector(base); P.phase = r.random(); P.zero = base.z; P.tall = .4; leaflet = curve_of([(0, .12), (.15, .50), (.40, .90), (.62, 1), (.82, .82), (.95, .45), (1, .20)])
    for i in range(9):
        t = i / 8; w = i * GOLD + r.uniform(-.2, .2); d = Vector((math.cos(w), math.sin(w), 0)); el = .35 + .75 * t; L = R * r.uniform(.72, .95); tip = base + d * L * math.cos(el) + UP * L * math.sin(el) * 1.05; e, v = P.stalk([base, base + d * L * .25 + UP * L * .6, tip], .0014, .0011, sides=3, steps=4); up = UP + d * .45; s = d.cross(UP).normalized(); q = R * r.uniform(.37, .46) * (.7 if t > .8 else 1); f = d + UP * r.uniform(-.15, .15)
        for a, k in ((0, 1.0), (1.25, .92), (-1.25, .92)): P.leaf("leaf-strawberry", e, f * math.cos(a) + s * math.sin(a), up, q * k, q * .86, leaflet, r.randrange(999), nx=1, ny=7, jag=.12, fold=.34, droop=r.uniform(.3, .7), curl=.02, thick=.0006)
    for i in range(flowers):
        w = r.uniform(0, TAU); d = Vector((math.cos(w), math.sin(w), 0)); tip = base + d * R * .55 + UP * R * .72; P.stalk([base, base + UP * R * .6 + d * R * .1, tip], .0009, .0008, sides=3, steps=4); a, x, y = around(d * .6 + UP)
        for k in range(5): v = k * TAU / 5; o = x * math.cos(v) + y * math.sin(v); P.leaf("petal-daisy-white", tip + o * .002, o + a * .15, a, .0105, .0115, curve_of([(0, .3), (.3, .8), (.6, 1), (.9, .7), (1, .3)]), r.randrange(999), ny=3, fold=.1, droop=.2, flutter=.4); P.leaf("leaf-strawberry", tip - a * .001, x * math.cos(v + .6) + y * math.sin(v + .6), a, .010, .005, LANCE, k, ny=2, flutter=.4)
        P.bead("daisy-heart-yellow", tip, a, [(0, .0036), (.0022, .0032), (.0036, .0014)], 7)
    for i in range(berries):                                                  # berries lie out on the soil or hang at the edge of the leaves
        w = r.uniform(0, TAU) if i % 3 else r.uniform(-2.2, -.9); d = Vector((math.cos(w), math.sin(w), 0)); s = r.uniform(.022, .031); p = base + d * R * r.uniform(.80, 1.05); p.z = soil_z(p.x, p.y) + s * .52; ax = (d + UP * .12).normalized(); P.stalk([base, base + d * R * .4 + UP * R * .55, p - ax * s * .45], .0010, .0009, sides=3, steps=5)
        P.bead("berry-strawberry", p + ax * s * .62, -ax, [(0, .0008), (s * .06, s * .16), (s * .22, s * .30), (s * .48, s * .42), (s * .74, s * .46), (s * .92, s * .38), (s * 1.02, s * .16)], 9, False, (1, .5)); a, x, y = around(-ax)
        for k in range(7): v = k * TAU / 7; o = x * math.cos(v) + y * math.sin(v); P.leaf("leaf-strawberry", p - ax * s * .40, o + a * -.15, a, s * .46, s * .19, LANCE, k, ny=2, droop=-.7, fold=.2, flutter=.2)


def basil(P, base, h, seed, stems=6):
    r = random.Random(seed); base = Vector(base); P.zero = base.z; P.tall = .5
    for k in range(stems):
        P.phase = r.random(); w = k * TAU / stems + r.uniform(-.3, .3); lean = 0 if k == 0 else r.uniform(.22, .42); d = Vector((math.cos(w), math.sin(w), 0)); L = h * r.uniform(.78, 1.05); tip = base + d * L * lean + UP * L * .95; P.stalk([base, base + UP * L * .5 + d * L * lean * .3, tip], .0022, .0014, sides=4, steps=5); n = 5
        for i in range(n):
            t = .28 + .72 * i / (n - 1); p = base.lerp(base + UP * L * .5 + d * L * lean * .3, t).lerp((base + UP * L * .5 + d * L * lean * .3).lerp(tip, t), t); a = i * math.pi / 2 + k; g = (.42 - .18 * max(0, t - .55) / .45) * L * .86
            for q in (0, math.pi): o = Vector((math.cos(a + q), math.sin(a + q), .35 + .5 * t)); P.leaf("leaf-basil", p + o * .006, o, UP - o * .2, g * r.uniform(.9, 1.15), g * .68, OVAL, r.randrange(999), nx=1, ny=5, fold=-.10, droop=.75, curl=.05, wave=.015, thick=.0006)


def chives(P, base, h, seed, n=42, heads=5):
    r = random.Random(seed); base = Vector(base)
    for i in range(n): w = r.uniform(0, TAU); q = math.sqrt(r.random()) * .026; onion(P, base + Vector((math.cos(w) * q, math.sin(w) * q, 0)), h * r.uniform(.8, 1.1), r.randrange(9999), 1, .0016, 3, 5)
    P.zero = base.z; P.tall = .35
    for i in range(heads):
        w = i * GOLD; d = Vector((math.cos(w), math.sin(w), 0)); P.phase = r.random(); tip = base + d * h * r.uniform(.12, .45) + UP * h * r.uniform(1.0, 1.18); e, v = P.stalk([base, base + UP * h * .6 + d * h * .05, tip], .0012, .0010, sides=4, steps=5); a, x, y = around(v)
        for k in range(30): c = math.acos(1 - 1.65 * (k + .5) / 30); g = k * GOLD; o = a * math.cos(c) + (x * math.cos(g) + y * math.sin(g)) * math.sin(c); P.leaf("petal-lavender", e + a * .005 + o * .003, o, a + x * .1, .0115 * r.uniform(.9, 1.1), .0062, OVAL, r.randrange(999), ny=2, fold=.4, flutter=.2)


def parsley(P, base, h, seed, n=17):
    r = random.Random(seed); base = Vector(base); P.zero = base.z; P.tall = .4
    for i in range(n):
        t = (i + .5) / n; w = i * GOLD; P.phase = r.random(); d = Vector((math.cos(w), math.sin(w), 0)); el = 1.35 - .95 * t; L = h * r.uniform(.80, 1.05); tip = base + d * L * math.cos(el) + UP * L * math.sin(el); e, v = P.stalk([base, base + UP * L * .5 + d * L * .08, tip], .0011, .0008, sides=3, steps=4, caps=False); s = v.cross(UP).normalized()
        for q in (0, 1.05, -1.05):
            f = (d + UP * .35) * math.cos(q) + s * math.sin(q); c = e + f * h * .06
            for a in (0, .9, -.9): g = f * math.cos(a) + UP.cross(f).normalized() * math.sin(a); P.leaf("leaf-herb-fine", c, g, UP + d * .2, h * .150, h * .125, curve_of([(0, .1), (.35, .45), (.6, 1), (.75, .62), (.9, .55), (1, .1)]), r.randrange(999), ny=3, fold=.25, wave=.05, droop=.4)


def thyme(P, base, R, seed, n=17):
    r = random.Random(seed); base = Vector(base); P.zero = base.z; P.tall = .3
    for i in range(n):
        t = (i + .5) / n; w = i * GOLD; P.phase = r.random(); d = Vector((math.cos(w), math.sin(w), 0)); L = R * (.55 + .5 * t); pts = [base + d * R * .1, base + d * L * .45 + UP * R * (.62 - .25 * t), base + d * L + UP * R * (.50 - .42 * t) * r.uniform(.7, 1.2)]; P.stalk(pts, .0007, .0005, "wood-tan-natural", sides=3, steps=3, caps=False)
        for k in range(7):
            q = .2 + .8 * k / 6; p = pts[0] * (1 - q) ** 2 + pts[1] * 2 * q * (1 - q) + pts[2] * q * q; a = k * 1.57
            for g in (0, math.pi): o = Vector((math.cos(a + g + w), math.sin(a + g + w), .5)); P.leaf("leaf-herb-fine", p, o, UP, .0135, .0085, OVAL, r.randrange(999), ny=2, fold=.2)


# ------------------------------------------------------------------ the three plantings

def greens():
    """Loose lettuces, green and red in turn, with two rows of spring onions between them."""
    P = Plant(); r = random.Random(11)
    for row, y in enumerate((-.300, .305)):
        for i in range(5): x = -.62 + .31 * i + r.uniform(-.015, .015); yy = y + r.uniform(-.015, .015); lettuce(P, (x, yy, soil_z(x, yy) - .003), r.uniform(.125, .150), r.randrange(9999), (i + row) % 2 == 1, 19)
    for y in (-.055, .060):
        for i in range(17): x = -.70 + .0875 * i + r.uniform(-.012, .012); yy = y + r.uniform(-.008, .008); onion(P, (x, yy, soil_z(x, yy)), r.uniform(.20, .27), r.randrange(9999), r.choice((3, 4, 4)))
    P.done("bed-greens")


def peas():
    """Peas on a net between three canes, and three young tomato plants in front of them."""
    S = []; r = random.Random(21); y = .20; top_ = SOIL + 1.02
    cane = lambda a, b, q: S.append(pipe("cane", [Vector(a).lerp(Vector(b), t / 8) for t in range(9)], [q * (1.10 if k % 2 else .96) for k in range(9)], "cane-bamboo", 8))
    for x in (-.70, 0, .70): cane((x, y, SOIL - .12), (x + r.uniform(-.01, .01), y, top_ + r.uniform(.02, .05)), .0065)
    cane((-.77, y - .0125, top_), (.77, y - .0125, top_ + .006), .0060); cane((-.77, y - .0125, SOIL + .07), (.77, y - .0125, SOIL + .074), .0055); T = "rope-jute"
    for x in (-.70, 0, .70):
        for z in (top_ + .002, SOIL + .072):
            for k in range(3): S.append(pipe("tie", [(x + .011 * math.cos(a) * (1 if k < 2 else 1.1), y - .006 + .0155 * math.sin(a), z + (k - 1) * .005 + .010 * math.cos(a) * (1 if k % 2 else -1)) for a in (TAU * q / 10 for q in range(10))], .0011, T, 4, closed=True))
    zs = [SOIL + .072 + (top_ - SOIL - .072) * k / 7 for k in range(1, 7)]
    for z in zs: S.append(pipe("net", [(-.70 + 1.40 * t / 12, y + (.004 if t % 2 else -.001), z - .010 * math.sin(math.pi * ((t / 6) % 1))) for t in range(13)], .0011, T, 4, caps=False))
    for k in range(1, 12):
        x = -.70 + 1.40 * k / 12
        if k != 6: S.append(pipe("net", [(x + .004 * math.sin(q * 2.1 + k), y - .013 + .014 * (0 < q < 7), SOIL + .072 + (top_ - SOIL - .072) * q / 7) for q in range(8)], .0011, T, 4, caps=False))
    for x in (-.52, .0, .52): cane((x + .022, -.24, SOIL - .10), (x + .030, -.235, SOIL + .55), .0055)
    fuse("bed-trellis", S); P = Plant()
    for i in range(11): x = -.66 + .132 * i + r.uniform(-.015, .015); yy = y - .03 * (1 if i % 2 else -1); pea(P, (x, yy, soil_z(x, yy) - .004), r.uniform(.62, .98), r.randrange(9999), y)
    for x in (-.52, .0, .52): tomato(P, (x, -.24, soil_z(x, -.24)), r.uniform(.25, .31), r.randrange(9999))
    P.done("bed-peas")


def berries():
    """Strawberries in flower and fruit in front, herbs behind: chives, basil, parsley, and thyme."""
    P = Plant(); r = random.Random(31)
    for row, y in enumerate((-.330, -.055)):
        for i in range(4): x = -.60 + .36 * i + .15 * row - .02 + r.uniform(-.02, .02); yy = y + r.uniform(-.015, .015); strawberry(P, (x, yy, soil_z(x, yy)), r.uniform(.135, .165), r.randrange(9999), 3 if row == 0 else 2, 2)
    g = lambda x, y: (x, y, soil_z(x, y))
    chives(P, g(-.62, .29), .21, 1); basil(P, g(-.30, .28), .215, 2); basil(P, g(-.06, .31), .19, 3, 5); parsley(P, g(.24, .29), .20, 4); thyme(P, g(.52, .20), .115, 5); thyme(P, g(.66, .36), .095, 6, 13); P.done("bed-berries")
