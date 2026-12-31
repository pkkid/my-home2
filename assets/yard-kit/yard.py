"""The carved flower pot, garden tools on a rail, a stack of clay pots, timber borders with wood chips, and field stones."""
from shed_parts import *
from shed_parts import bed as ground_cover


def turned(name, prof, mat, segments=48):
    """lathe() with the texture wrapped around it in whole repeats, so there is no seam. u goes around, v along the outline."""
    S = material_spec(mat)["size_m"]; o = lathe(name, prof, mat, segments=segments); arc = [0.0]
    for a, b in zip(prof, prof[1:]): arc.append(arc[-1] + math.dist(a, b))
    turns = max(1, round(TAU * max(r for r, _ in prof) * .9 / S[0])); me = o.data; uv = (me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")).data
    for f in me.polygons:
        mid = math.atan2(f.center.y, f.center.x)
        for l in f.loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co; r = math.hypot(c.x, c.y); a = mid if r < 1e-6 else mid + (math.atan2(c.y, c.x) - mid + math.pi) % TAU - math.pi
            k = min(range(len(prof)), key=lambda q: math.dist((r, c.z), prof[q])); uv[l].uv = (a / TAU * turns, arc[k] / S[1])
    return o


# ------------------------------------------------------------------ carved pot

def tulip(P, base, h, seed, cell, lean):
    r = random.Random(seed); base = Vector(base); P.phase = r.random(); tip = base + Vector(lean) * h + UP * h; e, v = P.stalk([base, base + UP * h * .55 + Vector(lean) * h * .15, tip], .0032, .0026, sides=6, steps=6); a, x, y = around(v + UP); S = r.uniform(.050, .058)
    for ring in range(2):
        for k in range(3):
            w = (k + .5 * ring) * TAU / 3 + seed; o = x * math.cos(w) + y * math.sin(w); P.leaf("petal-peony", e + o * (.0045 - .001 * ring) + a * .001, o * .85 + a, a - o * .85, S, S * .74, curve_of([(0, .34), (.22, .82), (.48, 1), (.75, .80), (.93, .34), (1, .06)]), r.randrange(999), cells=(4, 1), cell=cell, nx=2, ny=6, fold=.42, droop=-1.10 + r.uniform(-.1, .12), follow=True, thick=.0006, flutter=.15)
    for k in range(2): w = k * 2.8 + seed; d = Vector((math.cos(w), math.sin(w), 0)); P.leaf("leaf-grass-soft", base + d * .004, d * .28 + UP, UP * .28 - d, h * r.uniform(.72, .88), .040, curve_of([(0, .5), (.2, .85), (.45, 1), (.75, .66), (.92, .26), (1, .03)]), r.randrange(999), nx=2, ny=8, fold=.42, droop=r.uniform(.4, .9), twist=r.uniform(-.5, .5), thick=.0008, flutter=.3)


def planter():
    """Rounded square pot with a rolled rim on a round saucer, tulips above pansies and daisies. Origin: middle of the saucer, on the ground."""
    n = 96; SW, SH = 1.28, 0.28; foot, top_ = 0.026, 0.306
    def sq(R, p, z): q = []; return [(R * math.copysign(abs(math.cos(a)) ** (2 / p), math.cos(a)), R * math.copysign(abs(math.sin(a)) ** (2 / p), math.sin(a)), z) for a in (TAU * i / n - math.pi * .75 for i in range(n))]
    side = [(t, .108 + .072 * math.sin(t * math.pi / 2 * 1.02) ** .85 + .004 * math.sin(math.pi * t)) for t in (j / 18 for j in range(19))]; pw = lambda t: 2.35 + 1.75 * t; V, F, T = [], [], []
    for t, R in side: V += sq(R, pw(t), foot + (top_ - foot) * t)
    ref = [Vector(q) for q in sq(.17, 3.4, 0)]; arc = [0.0]                   # the carving goes around by length, not by angle, or it would stretch at the corners
    for i in range(n): arc.append(arc[-1] + (ref[(i + 1) % n] - ref[i]).length)
    arc = [a / arc[-1] for a in arc]
    for j in range(18):
        for i in range(n): i2 = (i + 1) % n; F.append((j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i)); T.append([(SW * arc[a], SH * b / 18) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    mesh_from("planter-pot", V, F, "terracotta-carved", T, angle=70); R0 = side[-1][1]
    V, F = [], []; prof = [(R0 - .001, top_ - .004), (R0 + .008, top_ - .0035), (R0 + .0155, top_ + .002), (R0 + .0185, top_ + .011), (R0 + .0150, top_ + .020), (R0 + .006, top_ + .0245), (R0 - .005, top_ + .0215), (R0 - .012, top_ + .013), (R0 - .0135, top_ - .002), (R0 - .017, top_ - .050)]
    for R, z in prof: V += sq(R, pw(1), z)
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]; G = material_spec("terracotta-red-wash")["size_m"]; go = round(8 * .165 / G[0]); up = [0.0]
    for q, w in zip(prof, prof[1:]): up.append(up[-1] + math.dist(q, w))
    T = [[(go * G[0] * arc[a], up[b]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))] for j in range(len(prof) - 1) for i in range(n)]; rim = mesh_from("rim", V, F, "terracotta-red-wash", T, angle=70)
    foot_ = turned("foot", [(0, foot - .012), (.100, foot - .012), (.107, foot - .009), (.1085, foot + .001)], "terracotta-red-wash", segments=48); dish = turned("dish", [(0, 0), (.140, 0), (.150, .003), (.163, .030), (.166, .0335), (.163, .0365), (.158, .0350), (.147, .0145), (.140, .0120), (0, .0120)], "terracotta-red-wash", segments=56); smooth(dish, 50); fuse("planter-rim", [rim, foot_, dish])
    zs = top_ - .016; V = [(0, 0, zs + .010)]; m = 9; F = []
    for j in range(1, m + 1): V += [(x, y, z + .010 * (1 - (j / m) ** 2) + .004 * noise.noise(Vector((x * 40, y * 40, 3)))) for x, y, z in sq((R0 - .0125) * j / m, pw(1), zs)]
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + (j - 1) * n + i, 1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j - 1) * n + (i + 1) % n) for j in range(1, m) for i in range(n)]; s = mesh_from("planter-soil", V, F, "soil-potting", angle=80); world_uv(s)
    P = Plant(tall=.40); P.zero = zs; r = random.Random(4); z = zs + .004
    for i in range(9): w = i * GOLD; q = .030 + .082 * math.sqrt((i + .3) / 9); d = Vector((math.cos(w), math.sin(w), 0)); tulip(P, d * q + UP * z, r.uniform(.245, .315), r.randrange(999), (1, 1, 2)[i % 3], d * r.uniform(.06, .20))
    for i in range(9):
        w = i * TAU / 9 + .2; d = Vector((math.cos(w), math.sin(w), 0)); q = d * .134 + UP * z
        if i % 3 < 2: pansies(P, q, .082, r.randrange(999), heads=3, leaves=13, front=d + UP * .25, yellow=i % 2 == 0)
        else: daisies(P, q, .080, r.randrange(999), heads=5, leaves=15, front=d + UP * .3, R=.017)
    for i in range(5): w = i * TAU / 5 + .7; d = Vector((math.cos(w), math.sin(w), 0)); trailer(P, d * .155 + UP * z, d, r.uniform(.07, .14), r.randrange(999), over=.046, n=9, size=.020)
    P.done("planter-plants")


# ------------------------------------------------------------------ tools

ASH, STEEL, DARK = "wood-maple", "steel-brushed", "metal-green-dark"


def handle(top_, bottom, r0=.0150, r1=.0165, mat=ASH):
    a, b = Vector(top_), Vector(bottom); n = 8; pts = [a.lerp(b, t / n) for t in range(n + 1)] + [b + (b - a).normalized() * q for q in (.004, .008, .0105)]; return pipe("handle", pts, [r0 + (r1 - r0) * t / n for t in range(n + 1)] + [r1 * .94, r1 * .74, r1 * .35], mat, 14, "dynamic")


def blade(name, outline, dish, mat, thick=.0020, rows=14, cols=8):
    """A bent sheet: outline gives the half width at t (0 at the shoulders, 1 at the tip), dish how far (x, t) bends to the front. Returns it lying in the x z plane, tip up."""
    V, F = [], []; L = outline[1]; f = outline[0]
    for s in (0, 1):
        for j in range(rows + 1):
            t = j / rows; w = f(t)
            for i in range(cols + 1): x = (i / cols * 2 - 1); V.append((x * w, dish(x, t) + s * thick, t * L))
    m = cols + 1; k = m * (rows + 1); g = lambda s, j, i: s * k + j * m + i
    for j in range(rows):
        for i in range(cols): F += [(g(0, j, i), g(0, j, i + 1), g(0, j + 1, i + 1), g(0, j + 1, i)), (g(1, j, i), g(1, j + 1, i), g(1, j + 1, i + 1), g(1, j, i + 1))]
    ring = [(0, i) for i in range(cols)] + [(j, cols) for j in range(rows)] + [(rows, i) for i in range(cols, 0, -1)] + [(j, 0) for j in range(rows, 0, -1)]; F += [(g(0, *a), g(1, *a), g(1, *b), g(0, *b)) for a, b in zip(ring, ring[1:] + ring[:1])]
    return mesh_from(name, V, F, mat, role="dynamic", angle=40, fix=True)


def tool_wall():
    """A plain board on the studs with steel hooks: spade, shovel, leaf rake, and hand tools, all hanging by the head. A small open shelf stands at the left. Origin: middle, on the floor. Back at y = +0.2."""
    S = "lumber-spruce"; B = .20; R = 1.33; P = [lumber("rail", (-.60, B - .019, R - .045), (.60, B, R + .045), S, "x", 3, .003)]
    P += [bolt((x, B - .019, R + z), (0, -1, 0), .0045, "steel-galvanized", False, False) for x in (-.57, -.164, .242, .57) for z in (-.022, .022)]; hooks = {"spade": .000, "shovel": .212, "rake": .456}
    for x in hooks.values():                                                 # a plate with two prongs
        P.append(box("hook", (x - .030, B - .0215, R - .012), (x + .030, B - .019, R + .012), "steel-galvanized", bevel=.0008))
        for e in (-1, 1): P.append(pipe("prong", round_corners([(x + e * .0235, B - .020, R), (x + e * .0235, B - .085, R), (x + e * .0235, B - .097, R + .022)], .012, 4), .0032, "steel-galvanized", 8))
    for x in (-.50, -.40, -.30): P.append(pipe("peg", round_corners([(x, B - .018, R), (x, B - .060, R + .001), (x, B - .068, R + .018)], .010, 4), .0030, "steel-galvanized", 8))
    fuse("tool-rail", P); x0, x1, y0, y1 = -.60, -.10, -.145, B - .004; Q = []
    for x in (x0, x1 - .022):
        for k in (0, 1): a = y0 + k * (y1 - y0 + .003) / 2; Q.append(lumber("side", (x, a, 0), (x + .022, a + (y1 - y0 - .003) / 2, .80), S, "z", 11 + int(x * 10) + k, .003))
    for z in (.10, .44, .778):
        for k in (0, 1): a = y0 + k * (y1 - y0 + .003) / 2; Q.append(lumber("shelf", (x0 + .0222, a + .001, z), (x1 - .0222, a + (y1 - y0 - .003) / 2 - .001, z + .022), S, "x", 21 + int(z * 100) + k, .003))
    Q += [lumber("brace", (x0 + .0222, y1 - .018, .70), (x1 - .0222, y1, .777), S, "x", 31, .003)] + [bolt((x, y, z + .011), (-1 if x < -.3 else 1, 0, 0), .0038, "steel-galvanized", False, False) for x in (x0, x1) for z in (.10, .44, .778) for y in (-.09, .10)]; fuse("tool-shelf", Q)
    y = B - .058; top_ = R + .012                                            # tools hang with their shoulders on the prongs
    def finish(name, x, parts): o = fuse(name, parts); o["role"] = "dynamic"; hang(o, (x, y, top_)); return o
    x = hooks["shovel"]; f = curve_of([(0, .100), (.05, .112), (.35, .116), (.62, .100), (.84, .062), (.95, .028), (1, .004)]); b = blade("blade", (f, .290), lambda u, t: .030 * (u * u) - .030 - .035 * math.sin(math.pi * t * .5) + .012 * (1 - t), STEEL); shift(b, (x, y, top_)); parts = [b]
    parts += [pipe("socket", [(x, y - .030, top_ + .075), (x, y - .022, top_ + .030), (x, y - .008, top_ - .030), (x, y, top_ - .110), (x, y, top_ - .230)], [.004, .013, .0195, .0200, .0190], STEEL, 16, "dynamic"), handle((x, y, top_ - .215), (x, y, .115))] + [box("step", (x + min(e * .030, e * .102), y - .010, top_ - .004), (x + max(e * .030, e * .102), y + .010, top_ - .0008), STEEL, bevel=.001, role="dynamic") for e in (-1, 1)] + [bolt((x, y - .0192, top_ - .19), (0, -1, 0), .0045, STEEL, False, False, "dynamic")]; finish("tool-shovel", x, parts)
    x = hooks["spade"]; f = curve_of([(0, .090), (.5, .086), (.9, .080), (1, .078)]); b = blade("blade", (f, .280), lambda u, t: -.012 - .010 * math.sin(math.pi * t * .5) + .006 * u * u, STEEL, rows=8); shift(b, (x, y, top_)); parts = [b, box("step", (x - .090, y - .016, top_ - .004), (x + .090, y + .010, top_ - .0004), STEEL, bevel=.001, role="dynamic"), pipe("socket", [(x, y - .016, top_ + .11), (x, y - .013, top_ + .05), (x, y - .006, top_ - .02), (x, y, top_ - .10), (x, y, top_ - .24)], [(.004, .003), (.013, .008), (.0185, .0170), .0195, .0185], STEEL, 16, "dynamic")]
    zb = .345; parts += [handle((x, y, top_ - .22), (x, y, zb + .085), .0150, .0155)]; g = [(x - .048, y, zb + .008), (x - .048, y, zb + .030), (x - .012, y, zb + .085)]; parts += [pipe("yoke", spline([(x + e * .050, y, zb), (x + e * .050, y, zb + .030), (x + e * .034, y, zb + .058), (x + e * .010, y, zb + .080), (x + e * .003, y, zb + .110)], 4), [(.0075 + .004 * t / 16, .0095 + .005 * t / 16) for t in range(17)], ASH, 12, "dynamic") for e in (-1, 1)] + [pipe("grip", [(x - .056, y, zb), (x - .050, y, zb), (x - .02, y, zb), (x + .02, y, zb), (x + .050, y, zb), (x + .056, y, zb)], [.008, .0118, .0135, .0135, .0118, .008], ASH, 14, "dynamic")]; finish("tool-spade", x, parts)
    x = hooks["rake"]; parts = [handle((x, y, top_ - .02), (x, y, .030), .0125, .0140), pipe("ferrule", [(x, y, top_ - .10), (x, y, top_ + .025)], .0150, DARK, 14, "dynamic")]; n = 19
    for i in range(n):                                                       # flat springy tines in a fan, hooked at the end
        u = i / (n - 1) * 2 - 1; a = u * .36; L = .345 - .025 * u * u; d = Vector((math.sin(a), 0, math.cos(a))); s0 = Vector((x + u * .012, y - .002, top_ - .005)); pts = [s0 + d * L * t - Y * .022 * t * t for t in (0, .33, .66, .93)] + [s0 + d * (L * .965) - Y * .031, s0 + d * (L * .972) - Y * .052]; V, F = [], []; w = .0034; sd = Vector((d.z, 0, -d.x))
        for p in pts: V += [p - sd * w, p + sd * w, p + sd * w + Y * .0011, p - sd * w + Y * .0011]
        V[-4:] = [q + Vector((0, 0, 0)) for q in V[-4:]]
        for j in range(len(pts) - 1): F += [(j * 4 + q, j * 4 + (q + 1) % 4, j * 4 + 4 + (q + 1) % 4, j * 4 + 4 + q) for q in range(4)]
        F += [(3, 2, 1, 0), tuple(len(V) - 4 + q for q in range(4))]; parts.append(mesh_from("tine", V, F, DARK, role="dynamic", angle=30, fix=True))
    for t, h in ((.42, .009), (.70, .007)):                                  # the bars that hold the fan open
        line = [Vector((x + u * .012, y - .002, top_ - .005)) + Vector((math.sin(u * .36), 0, math.cos(u * .36))) * (.345 - .025 * u * u) * t - Y * (.022 * t * t + .0022) for u in (q / 8 - 1 for q in range(17))]; parts.append(pipe("bar", line, [(.0012, h / 2)] * 17, DARK, 8, "dynamic"))
    parts.append(prism("hub", [(top_ - .035, x - .017), (top_ - .035, x + .017), (top_ + .045, x + .034), (top_ + .045, x - .034)], y - .010, y + .006, "y", DARK, .003, 2, "dynamic")); finish("tool-leaf-rake", x, parts)
    for x, kind in ((-.50, "trowel"), (-.40, "fork"), (-.30, "claw")):       # hand tools, hanging from a cord through the grip
        yy = B - .062; zt = R + .004; H_ = oval("grip", [(x, yy, zt - .020 - q) for q in (0, .004, .016, .045, .075, .100, .112, .116)], [(.010, .010), (.019, .018), (.024, .022), (.0265, .0240), (.0235, .0215), (.0250, .0225), (.0190, .0180), (.012, .012)], X, 14, 2.2, ASH); a = zt - .136; parts = [H_, pipe("cord", [(x + .010 * math.sin(t), yy + .002, zt - .014 + .021 * math.cos(t)) for t in (TAU * q / 12 for q in range(12))], .0013, "rope-jute", 5, "dynamic", closed=True), pipe("shank", [(x, yy, a + .012), (x, yy, a - .006), (x, yy - .012, a - .030), (x, yy - .006, a - .052)], .0043, STEEL, 9, "dynamic")]
        if kind == "trowel": q = blade("blade", (curve_of([(0, .012), (.10, .034), (.45, .036), (.80, .024), (1, .003)]), .150), lambda u, t: .012 * u * u - .012, STEEL, .0016, 10, 6); shift(q, (x, yy + .006, a - .040), Matrix.Rotation(math.pi, 4, "Y")); parts.append(q)
        else: parts += [pipe("tine", spline([(x + u * .3, yy - .006, a - .046), (x + u, yy - .006, a - .064), (x + u * 1.05, yy - (.012 if kind == "fork" else .030), a - .105), (x + u * 1.05, yy - (.006 if kind == "fork" else .012), a - (.165 if kind == "fork" else .128))], 4), [.0034] * 10 + [.0028, .0018, .0006], STEEL, 7, "dynamic") for u in (-.026, 0, .026)]
        o = fuse("tool-hand-" + kind, parts); o["role"] = "dynamic"


def pots():
    """Plain clay pots: a leaning stack of four and one with its saucer. Origin: middle, on the shelf."""
    P = []; M = "terracotta-clay"
    def pot(R, h, wall=.0055): rim = h * .20; return turned("pot", [(0, 0), (R * .64, 0), (R * .655, .0015), (R * .90, h - rim), (R * .985, h - rim + .0005), (R, h - rim + .003), (R, h - .002), (R - .0015, h), (R - wall, h), (R - wall - .001, h - .002), (R * .66 - wall, .0075), (.010, .0070), (.010, .004), (0, .004)], M, segments=28)
    z = 0; r = random.Random(2)
    for k, (R, h) in enumerate(((.078, .135), (.077, .133), (.0775, .134), (.076, .132))): o = pot(R, h); smooth(o, 40); shift(o, (-.085 + r.uniform(-.0015, .0015), r.uniform(-.0015, .0015), z), Matrix.Rotation(math.radians(r.uniform(-.8, .8)), 4, "X") @ Matrix.Rotation(k * 1.3, 4, "Z")); P.append(o); z += .0285
    d = turned("saucer", [(0, 0), (.062, 0), (.066, .002), (.072, .018), (.0705, .0205), (.068, .019), (.0625, .0065), (0, .0065)], M, segments=40); o = pot(.066, .112); smooth(o, 40); shift(o, (.085, 0, .0067)); shift(d, (.085, 0, 0)); fuse("clay-pots", P + [d, o])


# ------------------------------------------------------------------ borders

def play_border():
    """Timber frame of the play area, 6.3 x 3.2 outside, filled with wood chips. z = 0 is the top of the chips; the timbers rise 5 cm above them and go three courses deep, because the lawn falls a little toward +x."""
    x, y, t = 3.15, 1.60, .14; timber_frame("play-border-timbers", -x, x, -y, y, .050, 0, 3, 21); ix, iy = x - t, y - t; o = ground_cover("play-border-chips", -ix - .008, ix + .008, -iy - .008, iy + .008, 0, "wood-chips-tan", 9, .016, .12); h = o.data
    pebbles("play-border-loose-chips", 900, "wood-chips-tan", 6, (.020, .055), lambda r: (r.uniform(-ix + .03, ix - .03), r.uniform(-iy + .03, iy - .03), 0.006) if True else None, chips=True); q = bpy.data.objects["play-border-loose-chips"].data
    for k in range(0, len(q.vertices), 8):                                    # each lies on the uneven bed
        c = sum((q.vertices[k + i].co for i in range(8)), Vector()) / 8; z = .016 * noise.noise(Vector((c.x * 2.1, c.y * 2.1, 9))) + .016 * .45 * noise.noise(Vector((c.x * 8, c.y * 8, 9)))
        for i in range(8): q.vertices[k + i].co.z += z
    q.update()


def strip_edging():
    """Timber edge of the planting strip along the garage: a long side and two ends, open toward the wall at +x. z = 0 is the soil; the timbers rise 6 cm above it, two courses."""
    L, w, t, hi = 6.90, .848, .12, .12; P = []; r = random.Random(5)
    for c in range(2):
        zt = .060 - c * hi; zb = zt - hi + .001; zm = (zt + zb) / 2; xs = (-L / 2, -L / 2 + (2.44 if c == 0 else 1.3), -L / 2 + (4.88 if c == 0 else 3.74), L / 2) if c == 0 else (-L / 2, -L / 2 + 1.3, -L / 2 + 3.74, -L / 2 + 6.18, L / 2)
        for a, b in zip(xs, xs[1:]):
            s, e = a + .0015, b - .0015; prof = ([(s, zm + .0008), (s + t, zm + .0008), (s + t, zb)] if a == -L / 2 else [(s, zb)]) + ([(e - t, zb), (e - t, zm + .0008), (e, zm + .0008)] if b == L / 2 else [(e, zb)]) + [(e, zt), (s, zt)]; o = prism("timber", prof, -w / 2, -w / 2 + t, "x", "timber-landscape-brown", .007, 2); wood(o, Y, r.randrange(999)); P.append(o)
        for e in (-1, 1): a = -w / 2 + .0015; y0, y1 = sorted((e * (L / 2 - .0015), e * (L / 2 - t))); prof = [(zb, a), (zb, w / 2), (zt, w / 2), (zt, a + t), (zm - .0008, a + t), (zm - .0008, a)]; o = prism("timber", prof, y0, y1, "y", "timber-landscape-brown", .007, 2); wood(o, X, r.randrange(999)); P.append(o)
    P += [shift(lathe("spike", [(0, .0012), (.006, .0010), (.0078, .0002), (.0082, -.001)], "steel-galvanized", segments=14), (-w / 2 + t / 2, y, .0602)) for y in (-L / 2 + .06, -L / 2 + 2.35, -L / 2 + 2.53, -L / 2 + 4.79, -L / 2 + 4.97, L / 2 - .06)]; fuse("strip-edging", P)


def stones(own=None, seed=12):
    """A loose row of rounded field stones, half sunk in the ground. own: (size, x, y) of single stones instead."""
    r = random.Random(seed); P = []; x = -1.45
    def stone(s, at):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4 if s > .2 else 3, radius=1); off = Vector((r.uniform(0, 90), r.uniform(0, 90), 0)); cuts = [(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8))).normalized(), r.uniform(.66, .90)) for _ in range(8)]; fy, fz = r.uniform(.36, .50), r.uniform(.30, .40)
        for v in bm.verts:
            p = v.co.copy(); q = p * (1 + .20 * noise.noise(p * 1.1 + off) + .05 * noise.noise(p * 3.2 + off))
            for n, d in cuts: h = q.dot(n) - d; q = q - n * max(0, h) * .85                          # worn flat faces
            v.co = Vector((q.x * s * .56, q.y * s * fy, q.z * s * fz))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -s * .24], context="VERTS")       # the part in the ground
        me = bpy.data.meshes.new("stone"); bm.to_mesh(me); bm.free(); o = add("stone", me, "stone-field-gray"); smooth(o, 180); shift(o, at, Matrix.Rotation(r.uniform(-.6, .6), 4, "Z") @ Matrix.Rotation(r.uniform(-.2, .2), 4, "Y")); world_uv(o); du, dv = r.random(), r.random(); [setattr(l, "uv", (l.uv[0] + du, l.uv[1] + dv)) for l in o.data.uv_layers[0].data]; P.append(o)
    for s, a, b in own or []: stone(s, (a, b, s * .15))
    while x < 1.35 and not own:
        s = r.uniform(.13, .30); stone(s, (x + s * .5, r.uniform(-.07, .07), s * .15)); x += s * r.uniform(.92, 1.15)
        if r.random() < .4: q = r.uniform(.08, .13); stone(q, (x - s * .5, r.choice((-1, 1)) * (.10 + s * .5), q * .15))
    fuse("field-stones", P)
