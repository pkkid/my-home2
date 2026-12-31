"""Furniture of bedroom 2, bedroom 3, and the hall bath. Front at -Y, floor at z=0 unless a function says otherwise.
Each asset has a build.py that calls one of these. Drawers stay closed, like those of the other dressers, so there is a dark box behind them."""
import math, random
from kidkit import *
import shapes as sh

W1, BRASS, STEEL = "paint-furniture-white", "metal-brass-antique", "metal-black-powder"
gauss = lambda d, w: math.exp(-(d / w) ** 2)


def grid(name, P, mat, uv=None, role="shell", flip=False, angle=70):
    """A smooth surface through P[row][column], with coordinates in meters along both ways, or uv[row][column]."""
    m, n = len(P), len(P[0]); su, sv = material_spec(mat).get("size_m", [1, 1]); me = bpy.data.meshes.new(name); F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]; F = [f[::-1] for f in F] if flip else F
    if uv is None:
        uv = [[(0, 0)] * n for _ in range(m)]
        for i in range(m):
            for j in range(n): a = uv[i][j - 1][0] + math.dist(P[i][j], P[i][j - 1]) if j else 0; b = uv[i - 1][j][1] + math.dist(P[i][j], P[i - 1][j]) if i else 0; uv[i][j] = (a, b)
        uv = [[(a / su, b / sv) for a, b in r] for r in uv]
    me.from_pydata([tuple(p) for r in P for p in r], [], F); lay = me.uv_layers.new(name="UVMap"); flat = [t for r in uv for t in r]
    for l in me.loops: lay.data[l.index].uv = flat[l.vertex_index]
    o = add(name, me, mat, role=role); smooth(o, angle); return o


def stops(lo, hi, marks, r, step, near=(0.004, 0.010, 0.020)):
    """Grid lines, close together at the round edges and beside the marks."""
    s = {lo, lo + r * .3, lo + r, hi - r, hi - r * .3, hi} | {m + d * k for m in marks for d in (0, *near) for k in (-1, 1)}; s = sorted(q for q in s if lo <= q <= hi); out = [s[0]]
    for v in s[1:]:
        gap = v - out[-1]
        if gap < .0028 and v != hi: continue
        n = max(1, round(gap / step)); b = out[-1]; out += [b + gap * i / n for i in range(1, n + 1)]
    return out


def tufted(name, lo, hi, r, mat, marks, face="z", depth=0.012, dome=0.008, step=0.035, creases=True):
    """An upholstered block with buttons pressed into its good side. marks: places of the buttons in the two directions of that side. face: z (top) or -y (front)."""
    lo, hi = Vector(lo), Vector(hi); A, B = marks; turn = face == "-y"; a0, a1 = lo.x, hi.x; b0, b1 = (lo.z, hi.z) if turn else (lo.y, hi.y); T = (hi.y - lo.y) if turn else (hi.z - lo.z); near = lambda v, m: min((v - q for q in m), key=abs)
    def shape(p, n):
        up = max(0, n.z) ** 2; ex = 1 - (2 * (p.x - (a0 + a1) / 2) / (a1 - a0)) ** 6; ey = 1 - (2 * (p.y - (b0 + b1) / 2) / (b1 - b0)) ** 6; z = dome * max(0, ex) * max(0, ey); dx, dy = near(p.x, A), near(p.y, B); d = math.hypot(dx, dy); w = .8 + .3 * noise.noise(Vector((p.x * 9, p.y * 9, 2)))
        z -= depth * math.exp(-(d / .012) ** 1.4) + depth * .45 * gauss(d, .035)
        if creases: z -= depth * .30 * w * (gauss(dx, .006) * (.5 + .5 * math.cos(p.y * 40)) + gauss(dy, .006) * (.5 + .5 * math.cos(p.x * 40)))
        return Vector((0, 0, z * up)) + n * .0014 * noise.noise(p * 9)
    o = cushion_box(name, stops(a0, a1, A, r, step), stops(b0, b1, B, r, step), [0, T * .15, T * .5, T - r, T - r * .35, T], r, mat, shape, low=.006); parts = [o]
    for x in A:
        for y in B: b = lathe("button", [(.0110, -.003), (.0112, .001), (.0095, .0045), (.0055, .0062), (0, .0068)], mat, segments=14, role="shell"); smooth(b, 60); world_uv(b); b.data.transform(Matrix.Translation((x, y, T + dome - depth * 1.28))); parts.append(b)
    o = join(name, parts)
    if turn: o.data.transform(Matrix.Translation((0, hi.y, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    else: o.data.transform(Matrix.Translation((0, 0, lo.z)))
    o.data.update(); return o


# ---------------------------------------------------------------- pulls

def knob(x, z, y, mat=W1, k=1.0): return [place(turned("knob", [(.0085 * k, 0), (.0075 * k, .006 * k), (.0072 * k, .011 * k), (.0135 * k, .016 * k), (.0168 * k, .021 * k), (.0160 * k, .026 * k), (.0105 * k, .0295 * k), (0, .0305 * k)], mat, 24, angle=50), (x, y, z), (0, -1, 0))]


def bail(x, z, y, mat=BRASS):
    """A brass plate with a hollow behind a curved grip."""
    p = [box("plate", (x - .046, y - .003, z - .017), (x + .046, y + .0005, z + .017), mat, .0035, role="dynamic")]; line = [(x - .036, y - .004, z + .004), (x - .034, y - .018, z + .002), (x, y - .022, z - .002), (x + .034, y - .018, z + .002), (x + .036, y - .004, z + .004)]
    p.append(bar("grip", bend(line, 4), .014, .004, mat, across=(0, 0, 1), r=.0015, corner=1, role="dynamic")); return p


def cup(x, z, y, mat="metal-bronze-dark"):
    """A dark plate with a drop handle."""
    p = [box("plate", (x - .050, y - .0025, z - .016), (x + .050, y + .0005, z + .016), mat, .004, role="dynamic")] + [place(turned("post", [(.007, 0), (.006, .008), (.0045, .014), (0, .015)], mat, 14), (x + s * .034, y - .002, z + .004), (0, -1, 0)) for s in (-1, 1)]
    p.append(rod("bail", bend([(x - .034, y - .012, z + .004), (x - .036, y - .017, z - .012), (x, y - .019, z - .017), (x + .036, y - .017, z - .012), (x + .034, y - .012, z + .004)], 4), .0036, mat, 8)); return p


# ---------------------------------------------------------------- chests

def chest(W, D, H, rows, wood, pull, feet=.07, top=.028, over=.012, stile=.030, rail=.016, reeds=False, framed=False, glass=False, two=.45, seed=1, apron=True, open_low=None):
    """A chest of drawers. rows from the top: (share of the height, [shares of the width]). reeds: grooves across the upper part of each front. framed: a raised edge around each front."""
    F, B, X, T = -D / 2 + over, D / 2, W / 2 - over, H - top; p = []; q = []; G = "wood-brown-black" if wood != W1 else "paint-furniture-white"; bd = lambda n, lo, hi, al, s, b=.0015: board(n, lo, hi, wood, al, b, seed * 31 + s)
    p.append(bd("top", (-W / 2, -D / 2, T), (W / 2, B, H - (.005 if glass else 0)), "x", 1, .004))
    if glass: p.append(box("glass", (-W / 2 - .002, -D / 2 - .002, H - .0045), (W / 2 + .002, B - .004, H), "glass-table-frosted", .0012))
    for s in (-1, 1):
        p.append(bd("side", (s * X, F, 0), (s * (X - stile), F + .045, T), "z", 3 + s, .003)); p.append(bd("side", (s * (X - .002), F + .045, feet), (s * (X - .020), B - .045, T), "z", 6 + s)); p.append(bd("rear", (s * X, B - .045, 0), (s * (X - stile), B, T), "z", 9 + s, .003))
        if framed: p.append(bd("lower", (s * X, F + .044, feet), (s * (X - .012), B - .044, feet + .05), "y", 11 + s))
    inn = X - stile; low = feet + rail
    if apron:                                                     # a gently arched apron between the feet
        n = 14; arc = [(-inn + 2 * inn * i / n, feet - .004 - .030 * abs(2 * i / n - 1) ** 3) for i in range(n + 1)]; p.append(grain(extrude("apron", [(-inn, low)] + arc + [(inn, low)], .018, wood, "y", F + .004, .0012), "x", seed + 40))
    else: p.append(bd("base", (-inn, F + .004, feet), (inn, F + .024, low), "x", 41))
    bottom = low
    if open_low is not None: bottom = open_low; p += [bd("shelf", (-inn, F + .002, feet + rail - .018), (inn, B - .02, feet + rail), "x", 43), bd("floor", (-inn, F + .002, open_low - rail), (inn, B - .02, open_low), "x", 44), box("back", (-inn - .01, B - .016, feet), (inn + .01, B - .008, T), wood, 0)]
    p.append(box("case", (-X + .021, F + .026, bottom - .004), (X - .021, B - .006, T - .002), G, 0)); room = T - bottom - rail * (len(rows)); z = T
    for k, (share, cols) in enumerate(rows):
        p.append(bd("rail", (-inn, F + .003, z - rail), (inn, F + .026, z + .0005), "x", 50 + k)) if k or framed else None; z -= rail; h = room * share; x = -inn; wide = 2 * inn - rail * (len(cols) - 1)
        for j, c in enumerate(cols):
            w = wide * c; g = .0022; a, b, zl, zh = x + g, x + w - g, z - h + g, z - g; y = F + (.0075 if framed else .001)
            if framed:
                p.append(bd("front", (a, y, zl), (b, y + .016, zh), "x", 60 + 9 * k + j, .001)); e = .016
                for lo, hi in (((a, F + .0015, zl), (b, y + .002, zl + e)), ((a, F + .0015, zh - e), (b, y + .002, zh)), ((a, F + .0015, zl + e), (a + e, y + .002, zh - e)), ((b - e, F + .0015, zl + e), (b, y + .002, zh - e))): p.append(box("edge", lo, hi, wood, .0022))
            elif reeds:
                m = 4; r = .0095; p.append(bd("front", (a, y, zl), (b, y + .018, zh - m * r), "x", 60 + 9 * k + j, .002))
                for i in range(m): p.append(bd("reed", (a, y - .0015, zh - (i + 1) * r + .0004), (b, y + .016, zh - i * r - .0004), "x", 90 + 9 * k + j + i * 20, .0034))
            else: p.append(bd("front", (a, y, zl), (b, y + .018, zh), "x", 60 + 9 * k + j, .0025))
            at = [(a + b) / 2] if w < two else [a + (b - a) * t for t in (.2, .8)]
            for px in at: q += pull(px, (zl + zh) / 2 - (.012 if reeds else 0), y)
            if j < len(cols) - 1: p.append(bd("post", (x + w, F + .003, z - h), (x + w + rail, F + .026, z), "z", 80 + 7 * k + j))
            x += w + rail
        z -= h
    fuse("chest", [o for o in p if o]); fuse("pulls", q) if q else None


# ---------------------------------------------------------------- bedroom 2

def gray_bed():
    """Queen platform bed in dark gray cloth. The headboard holds a long open shelf over a tufted panel. Mattress and bedding are their own asset."""
    C = "bedroom-2-bed-cloth"; X, F, B, H = .815, -1.10, 1.10, 1.16; y = B - .215; p = []; bx = lambda lo, hi, r=.012: p.append(box("part", lo, hi, C, r))
    for s in (-1, 1): bx((s * X, y - .010, 0), (s * (X - .062), B, H - .004), .016); bx((s * (X - .002), F + .05, .045), (s * (X - .048), y - .004, .335), .014)
    bx((-X + .001, F, .045), (X - .001, F + .050, .335), .014); bx((-X + .0615, B - .035, .20), (X - .0615, B - .003, H - .02), .004); bx((-X + .0615, y + .004, H - .078), (X - .0615, B - .036, H - .004), .014); bx((-X + .0615, y + .055, .25), (X - .0615, B - .036, .952), .008)
    xs = [-.655 + .131 * i for i in range(11)]; p.append(tufted("panel", (-X + .063, y, .34), (X - .063, y + .058, .960), .020, C, (xs, [.86, .74, .62]), "-y", .011, .006, .045))
    fuse("bed", p); w = [box("slat", (-.765, F + .16 + i * .155, .222), (.765, F + .23 + i * .155, .240), "wood-maple", .002) for i in range(12)] + [box("beam", (-.03, F + .05, .16), (.03, y, .2215), "wood-maple", 0)]; fuse("slats", [grain(o, "x", i) for i, o in enumerate(w)])
    fuse("feet", [box("foot", (sx * .74, sy, 0), (sx * .66, sy + .08, .046), "plastic-black-matte", .003) for sx in (-1, 1) for sy in (F + .06, y - .16, -.1)])


def desk_black(W, D, H):
    k = "wood-black-brown-foil"; X, Y = W / 2, D / 2; t = .034; p = [board("top", (-X, -Y, H - t), (X, Y, H), k, "x", .0025, 3)]; m = [];  leg = .038
    for s in (-1, 1):
        for f in (-1, 1): m.append(box("leg", (s * (X - .004), f * (Y - .004), .004), (s * (X - .004 - leg), f * (Y - .004 - leg), H - t), STEEL, .002)); m.append(box("pad", (s * (X - .008), f * (Y - .008), 0), (s * (X - leg), f * (Y - leg), .0045), "plastic-black-matte", .001))
        m += [box("tie", (s * (X - .006), -Y + .04, H - t - leg), (s * (X - .034), Y - .04, H - t - .0005), STEEL, .0015), box("tie", (s * (X - .010), -Y + .04, .09), (s * (X - .032), Y - .04, .115), STEEL, .0015)]
    m.append(box("tie", (-X + .04, Y - .036, H - t - .036), (X - .04, Y - .012, H - t - .0005), STEEL, .0015)); m.append(box("tie", (-X + .04, Y - .034, .30), (X - .04, Y - .014, .325), STEEL, .0015)); fuse("top", p); fuse("frame", m)


def desk_mat(W, D, mat):
    P = outline(W / 2 - .001, D / 2 - .001, .014, 6); n = len(P); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = [[bm.verts.new((x * (1 - 2 * e / W), y * (1 - 2 * e / D), z)) for x, y in P] for z, e in ((0, .0008), (.0006, 0), (.0026, 0), (.0032, .0008))]
    for a, b in zip(L, L[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(L[-1]); bm.faces.new(L[0][::-1])
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (.5 + l.vert.co.x / W, .5 + l.vert.co.y / D)
    me = bpy.data.meshes.new("mat"); bm.to_mesh(me); bm.free(); o = add("mat", me, mat, role="shell"); smooth(o, 40); fuse("mat", [o, rod("edge", [(x, y, .0019) for x, y in P], .0018, "fabric-thread-slate", 6, closed=True, role="shell")])


def gaming_chair():
    """High back chair in black with a gray mesh middle and arms that are one closed loop."""
    import gamingchair as gc
    V, M = "vinyl-black", "fabric-mesh-gray"; H = 1.17; s, _ = gc.seat(V); b = gc.back((H - .470) / math.cos(math.radians(11)) - .004, V)
    from mathutils.bvhtree import BVHTree
    def panel(o, at, ray, w, h, mid, tag):
        """A mesh panel that lies on a cushion, with piping around it. at(u, v): where to look from."""
        t = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); G = []; U = []; ray = Vector(ray)
        for i in range(25):
            r = []; q = []
            for j in range(21):
                x, y = 2 * j / 20 - 1, 2 * i / 24 - 1; k = (1 - .5 * abs(x * y) ** 1.6 * .62); x, y = x * k, y * k; c = at(x * w / 2, mid + y * h / 2); h0, n, _, _ = t.ray_cast(c, ray)
                if h0 is None: raise ValueError(f'{tag}: nothing at {c}')
                r.append(h0 - ray * (.0045 if max(abs(2 * j / 20 - 1), abs(2 * i / 24 - 1)) < 1 else -.002)); q.append((x * w / 2 / su, y * h / 2 / sv))
            G.append(r); U.append(q)
        g = grid(tag, G, M, U); fix = sum((f.normal.dot(ray) for f in g.data.polygons)); 
        if fix > 0: g.data.flip_normals()
        edge = G[0][:-1] + [r[-1] for r in G[:-1]] + G[-1][:0:-1] + [r[0] for r in G[:0:-1]]; return [g, rod("piping", [p - ray * .004 for p in edge], .0042, V, 8, closed=True, role="shell")]
    su, sv = material_spec(M)["size_m"]; extra = panel(s, lambda x, y: Vector((x, y, 1.5)), (0, 0, -1), .31, .40, -.02, "mesh-seat") + panel(b[0], lambda x, z: Vector((x, -1.2, z)), (0, 1, 0), .30, .335, .665, "mesh-back")
    rest = [o for o in gc.frame("plastic-black-matte") if not (o.name.split(".")[0] in ("under", "sleeve", "button") or o.name.startswith("pad") and max(v.co.z for v in o.data.vertices) > .5 or o.name.startswith("pad") and False)]
    for o in list(bpy.data.objects):
        if o not in rest and o.name.split(".")[0] in ("under", "sleeve", "button", "pad"): bpy.data.objects.remove(o)
    for e in (-1, 1):
        x = e * .300; line = [(x, -.185, .470), (x, -.205, .560), (x + e * .004, -.150, .655), (x + e * .006, -.040, .690), (x + e * .006, .080, .682), (x, .165, .625), (x, .180, .530), (x, .135, .445), (x, .020, .415), (x, -.110, .420)]; P = bend(line + line[:1], 5)[:-1]; n = len(P); up = [max(0, (p.z - .60) / .09) for p in P]
        ring = [[p + Vector((math.cos(a) * (.018 + .010 * u), 0, 0)) + ((P[(i + 1) % n] - P[i - 1]).normalized().cross(Vector((1, 0, 0)))) * math.sin(a) * (.016 + .006 * u) for a in [2 * math.pi * k / 12 for k in range(12)]] for i, (p, u) in enumerate(zip(P, up))]; ring.append(ring[0]); o = grid("arm", [r + r[:1] for r in ring], V, flip=False); outward(o); b.append(o)
        rest += [box("bracket", (e * .22, y - .022, .385), (e * .292, y + .022, .400), STEEL, .002) for y in (-.09, .09)] + [box("bracket", (e * .286, y - .022, .385), (e * .300, y + .022, .440), STEEL, .002) for y in (-.09, .09)]
    body, r = join("upholstery", [s] + b + extra), join("frame", rest)
    for o in (body, r): o.data.transform(Matrix.Translation((0, -.0375, 0)))


def ledge(W, D, mat="bedroom-2-ledge-wood", lip=.030, t=.018, back=.034):
    """Picture ledge: a board with a low lip and a back rail. Origin: middle of the back on the wall, top of the board at z=0."""
    X = W / 2; p = [board("shelf", (-X, -D, -t), (X, 0, 0), mat, "x", .0015, 2)] + ([] if not back else [board("back", (-X, -.014, .0002), (X, 0, back), mat, "x", .0015, 5)])
    if lip: p.append(board("lip", (-X, -D, .0002), (X, -D + .012, lip - t), mat, "x", .0015, 8))
    fuse("shelf", p)


def flat_shelf(W, D, t, mat): fuse("shelf", [board("shelf", (-W / 2, -D, -t), (W / 2, 0, 0), mat, "x", .002, 3)])


def crown_shelf(W, D):
    """White shelf with a molded front and sides. Origin like the ledge."""
    prof = [(0, 0), (0, -.012), (.006, -.014), (.008, -.022), (.016, -.034), (.026, -.040), (.028, -.050)]; X = W / 2; R = [[(-X + i, 0, z), (-X + i, -D + i, z), (X - i, -D + i, z), (X - i, 0, z)] for i, z in prof]; bm = bmesh.new(); L = [[bm.verts.new(q) for q in r] for r in R]
    for a, b in zip(L, L[1:]):
        for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(L[0]); bm.faces.new(L[-1]); o = sh.finish("shelf", bm, W1, angle=30); world_uv(o)


def bookcase(W, D, H, n, mat, lift=.05):
    X, Y, t = W / 2, D / 2, .016; p = [board("side", (s * X, -Y, 0), (s * (X - t), Y, H - t), mat, "z", .0012, 3 + s) for s in (-1, 1)] + [board("top", (-X, -Y, H - t), (X, Y, H), mat, "x", .0012, 9), box("back", (-X + t, Y - .006, lift - t), (X - t, Y - .001, H - t), mat, 0), board("plinth", (-X + t, -Y + .012, 0), (X - t, -Y + .026, lift - t), mat, "x", 0, 11)]; zs = [lift + (H - t - lift + t) * i / n for i in range(n)]
    p += [board("shelf", (-X + t, -Y + .002, z - t), (X - t, Y - .006, z), mat, "x", .001, 20 + i) for i, z in enumerate(zs)]; fuse("shelf", p); return zs


def wall_tv(W=.735, H=.445):
    """A 32 inch class TV with a low stand on a wall bracket shelf, a black box under it. Origin: middle of the wall plate, on the wall, z=0 is the top of the shelf."""
    k, g, gl = "plastic-black-matte", "plastic-black-gloss", "screen-black-plain"; X = W / 2; y = -.135; z0 = .042; b, bb = .016, .030; p = []
    me = bpy.data.meshes.new("screen"); q = [(-X + b, y - .001, z0 + bb), (X - b, y - .001, z0 + bb), (X - b, y - .001, z0 + H - b), (-X + b, y - .001, z0 + H - b)]; me.from_pydata(q, [], [(0, 1, 2, 3)]); l = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): l.data[i].uv = c
    add("screen", me, "screen-black-gloss", role="dynamic")
    for lo, hi in (((-X, y - .006, z0), (X, y + .02, z0 + bb)), ((-X, y - .006, z0 + H - b), (X, y + .02, z0 + H)), ((-X, y - .006, z0 + bb), (-X + b, y + .02, z0 + H - b)), ((X - b, y - .006, z0 + bb), (X, y + .02, z0 + H - b))): p.append(box("bezel", lo, hi, g, .003))
    p += [box("body", (-X + .004, y + .008, z0 + .004), (X - .004, y + .030, z0 + H - .004), k, .006), box("hump", (-.26, y + .028, z0 + .04), (.26, y + .062, z0 + .30), k, .012), box("neck", (-.055, y + .006, .008), (.055, y + .030, z0 + .06), g, .006), box("foot", (-.165, -.215, .0005), (.165, -.020, .012), g, .005)]
    p += [box("shelf", (-.255, -.225, -.012), (.255, -.004, 0), k, .003), box("plate", (-.05, -.010, -.20), (.05, 0, .02), STEEL, .002), box("arm", (-.018, -.17, -.030), (.018, -.008, -.012), STEEL, .002), box("box", (-.048, -.045, -.190), (.048, -.010, -.030), k, .006)]
    p.append(rod("cable", bend([(.06, -.012, -.012), (.075, -.008, -.07), (.066, -.006, -.15), (.070, -.006, -.26)], 5), .0032, "rubber-black", 6)); fuse("tv", p)


def record_player():
    """Black record player under a clear lid, with a cloth front."""
    k = "lacquer-black-gloss"; W, D, H = .43, .34, .135; p = [box("case", (-W / 2, -D / 2, .012), (W / 2, D / 2, H), k, .006), box("cloth", (-W / 2 + .03, -D / 2 - .003, .032), (W / 2 - .03, -D / 2 + .004, .098), "fabric-speaker-black", .002), box("line", (-W / 2 + .025, -D / 2 - .0022, .102), (W / 2 - .025, -D / 2 + .003, .105), "metal-aluminum-satin", .0005)]
    p += [turned("foot", [(0, 0), (.016, 0), (.017, .013), (0, .013)], "rubber-black", 14) for _ in range(4)]; [p[-4 + i].data.transform(Matrix.Translation((x, y, 0))) for i, (x, y) in enumerate(((-.18, -.13), (.18, -.13), (-.18, .13), (.18, .13)))]
    disc = turned("record", [(0, H + .0165), (.004, H + .0165), (.0045, H + .010), (.050, H + .010), (.0505, H + .0094), (.150, H + .0094), (.151, H + .0085), (.150, H + .0074), (0, H + .0074)], "plastic-black-gloss", 48); lab = turned("label", [(.005, H + .0104), (.050, H + .0104), (.050, H + .0098)], "paint-c4302b", 32); pl = turned("platter", [(0, H - .001), (.146, H - .001), (.148, H + .003), (.147, H + .007), (0, H + .007)], "metal-aluminum-satin", 48)
    for o in (disc, lab, pl): o.data.transform(Matrix.Translation((-.045, 0, 0))); p.append(o)
    a = turned("pivot", [(.022, H - .001), (.022, H + .010), (.014, H + .012), (.012, H + .030), (0, H + .031)], "metal-aluminum-satin", 24); a.data.transform(Matrix.Translation((.165, .10, 0))); p += [a, rod("arm", bend([(.165, .135, H + .024), (.165, .10, H + .024), (.160, -.03, H + .022), (.120, -.105, H + .018)], 5), .0035, "metal-aluminum-satin", 8), box("head", (.100, -.128, H + .011), (.125, -.095, H + .020), "plastic-black-matte", .002)]; fuse("player", p)
    t = .003; z1 = H + .058; c = [box("lid", (-W / 2, -D / 2, z1 - t), (W / 2, D / 2, z1), "glass-lid-smoke", .001, role="glass")] + [box("lid", lo, hi, "glass-lid-smoke", 0, role="glass") for lo, hi in (((-W / 2, -D / 2, H + .001), (W / 2, -D / 2 + t, z1 - t)), ((-W / 2, D / 2 - t, H + .001), (W / 2, D / 2, z1 - t)), ((-W / 2, -D / 2 + t, H + .001), (-W / 2 + t, D / 2 - t, z1 - t)), ((W / 2 - t, -D / 2 + t, H + .001), (W / 2, D / 2 - t, z1 - t)))]; j = join("lid", c); j["role"] = "glass"


PIX = {"r": "#b3242a", "g": "#2f8a46", "d": "#14141a", "w": "#eceae2", "y": "#e8b93c", "b": "#2b6fb0", "s": "#e3a57c", "n": "#6b4427", "l": "#6fbf55"}
def pixels():
    """A parrot on a patch of grass, built of small square bricks on a stand. Our own picture."""
    art = """
.......dddd.......
.....ddrrrrdd.....
....drrrrrrrrd....
....drrwwrrrrd....
...ddrwdwrrrrrd...
..dyydwwwrrrrrd...
..dyyydrrrrrrrd...
..dyyddrrrrrrrrd..
...dd.drrrrryyrd..
......drrrryygbd..
......drrryyggbbd.
.....ddrrryggbbbd.
.....drrrrggbbbbd.
.....drrrrgbbbbd..
......drrrdbbbbd..
......ddrrddbbd...
..nnnnnyynnnybdnn.
.......d....dbbd..
............drbd..
............drrd..
.llgllggllgldrdl..
gggglgggggglgdggg.
ggngggngggnggggng.
nnnnnnnnnnnnnnnnn.""".strip("\n").split("\n"); s = .0165; p = []; H = len(art) * s
    for c, m in (("d", .036), ("n", .036), ("g", .036), ("l", .036), ("r", .032), ("w", .034), ("y", .034), ("b", .032)):
        part = []
        for i, row in enumerate(art):
            for a, r in __import__("itertools").groupby(range(len(row)), lambda j: row[j]):
                r = list(r)
                if a == c: x0, x1 = (r[0] - 8.7) * s, (r[-1] + 1 - 8.7) * s; z = H - i * s; part.append(box("px", (x0 + .0002, -m / 2, z - s + .0002 + .006), (x1 - .0002, m / 2, z - .0002 + .006), "paint-" + PIX[c][1:], .0009, role="dynamic"))
        p += part
    fuse("picture", p + [box("stand", (-.15, -.05, 0), (.15, .05, .0062), "plastic-black-gloss", .001)])


def alarm_clock():
    """Twin bell alarm clock in polished steel, standing at ten past ten."""
    C = "metal-chrome-polished"; z = .078; p = [turned("body", [(0, .026), (.054, .026), (.060, .020), (.061, 0), (.061, -.026), (.057, -.030), (.0545, -.030), (.0535, -.025), (.0535, -.022)], C, 40, angle=30)]; place(p[0], (0, 0, z), (0, 1, 0)); f = turned("face", [(0, 0), (.0536, 0)], "paint-f0eee6", 40); place(f, (0, -.0222, z), (0, -1, 0)); p.append(f)
    for i in range(12): a = math.radians(30 * i); q = box("mark", (-.0018 if i % 3 else -.0026, -.0232, .040 if i % 3 else .036), (.0018 if i % 3 else .0026, -.0221, .048), "plastic-black-matte", 0, role="dynamic"); q.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(a, 4, "Y")); p.append(q)
    for a, l, w in ((305, .027, .0022), (60, .040, .0016)): q = box("hand", (-w, -.0245, -.006), (w, -.0236, l), "plastic-black-matte", 0, role="dynamic"); q.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(a), 4, "Y")); p.append(q)
    for s in (-1, 1):
        d = Vector((s * .55, 0, .835)).normalized(); c = Vector((0, 0, z)) + d * .070; b = turned("bell", [(.0270, 0), (.0268, .004), (.0230, .013), (.0140, .020), (.0040, .0225), (.0035, .026), (0, .0265), (0, .022)], C, 28); place(b, c, d); p += [b, rod("stem", [Vector((0, 0, z)) + d * .058, c + d * .02], .003, C, 8), rod("leg", [(s * .030, 0, z - .052), (s * .045, 0, .003)], [.005, .0035], C, 10), turned("foot", [(0, 0), (.005, 0), (.0055, .003), (0, .006)], "rubber-black", 12)]; p[-1].data.transform(Matrix.Translation((s * .046, 0, 0)))
    p += [rod("handle", bend([(-.036, 0, z + .083), (-.030, 0, z + .105), (0, 0, z + .113), (.030, 0, z + .105), (.036, 0, z + .083)], 5), .0028, C, 8), rod("hammer", [(0, 0, z + .058), (0, 0, z + .084)], .0018, C, 6), ball_at((0, 0, z + .086), .006, C)]; fuse("clock", p)


def ball_at(c, r, mat, squash=(1, 1, 1), seg=16):
    o = lathe("ball", [(max(0, r * math.sin(math.pi * i / 10)) if 0 < i < 10 else 0, -r * math.cos(math.pi * i / 10)) for i in range(11)], mat, segments=seg, role="dynamic"); smooth(o, 180); o.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((*squash, 1))); return o


def mic_arm():
    """Studio microphone on a spring arm, clamped to a desk. Origin: on the desk top at the clamp."""
    k = STEEL; p = [box("clamp", (-.022, -.020, 0), (.022, .032, .010), k, .003), box("clamp", (-.018, .024, -.075), (.018, .032, .004), k, .002), box("clamp", (-.018, -.012, -.075), (.018, .028, -.067), k, .002), rod("screw", [(0, .002, -.067), (0, .002, -.036)], .004, "steel-brushed", 10), turned("pad", [(0, -.044), (.012, -.044), (.012, -.036), (0, -.036)], k, 16), turned("post", [(0, .01), (.013, .010), (.013, .055), (0, .056)], k, 18)]
    a, b, c = Vector((0, 0, .055)), Vector((-.10, .02, .36)), Vector((.22, -.14, .28))
    for u, v in ((a, b), (b, c)):
        side = (v - u).cross(Vector((0, 1, .2))).normalized() * .011; p += [rod("arm", [u + side * s, v + side * s], .0042, k, 8) for s in (-1, 1)]; d = (v - u).normalized(); n = 26; p.append(rod("spring", [u + d * (.05 + .10 * i / (n * 5)) + (d.orthogonal() * math.cos(i * 1.2566) + d.cross(d.orthogonal()) * math.sin(i * 1.2566)) * .0052 for i in range(n * 5)], .0009, "steel-brushed", 4))
    p += [ball_at(q, .013, k) for q in (a, b, c)]; m = c + Vector((.02, -.015, -.07)); p += [rod("neck", [c, c + Vector((.02, -.015, -.025))], .006, k, 10)]; o = turned("mic", [(0, -.085), (.018, -.083), (.023, -.075), (.023, -.005), (.0245, 0), (.0245, .004), (.023, .008), (.0225, .050), (.018, .062), (.008, .067), (0, .068)], k, 28); o.data.transform(Matrix.Translation(m) @ Matrix.Rotation(math.radians(155), 4, "X")); p.append(o)
    p.append(rod("ring", [m + Vector((.036 * math.cos(t), .036 * math.sin(t), .012)) for t in np.linspace(0, 6.02, 24)], .0035, k, 6, closed=True)); f = turned("filter", [(0, 0), (.055, 0), (.056, .002), (.055, .004), (0, .004)], "fabric-speaker-black", 32); place(f, m + Vector((.005, -.075, -.02)), (0, -1, .1)); p.append(f); p.append(rod("goose", bend([c, m + Vector((.05, -.04, .05)), m + Vector((.045, -.073, .01))], 5), .0025, k, 6)); fuse("arm", p)


# ---------------------------------------------------------------- bedding of both beds

def blanket(mat, cx, cy, wide, deep, over, bed, step=.024, turn=.02, tris=5200, lift=.012, thick=.010, seed=3, low=.05):
    """A blanket that lies across a made bed. over: the cloth under it. bed: (lo, hi) of the block it falls over."""
    import bedding, drape, kidsoft as soft
    from mathutils.bvhtree import BVHTree
    u, v = np.linspace(-wide / 2, wide / 2, round(wide / step) + 1), np.linspace(-deep / 2, deep / 2, round(deep / step) + 1); uu, vv = np.meshgrid(u, v); block = drape.rounded_block(tuple(np.array(bed[0]) - (.030, .030, 0)), tuple(np.array(bed[1]) + (.030, .030, .030)), .07, .6); tree = BVHTree.FromObject(over, bpy.context.evaluated_depsgraph_get()); count = [0]
    def hit(P, before):
        P = block(P, before); P[..., 2] = np.maximum(P[..., 2], low); count[0] += 1
        if count[0] > 1400 and count[0] % 8 == 0:
            for i in range(P.shape[0]):
                for j in range(P.shape[1]):
                    q = Vector(P[i, j]); h, n, _, d = tree.find_nearest(q, .12)
                    if h is not None:
                        s = (q - h).dot(n)
                        if s < lift: P[i, j] += np.array(n * (lift - s))
        return P
    flat = np.stack([cx + uu - turn * vv, cy + vv + turn * uu, np.full_like(uu, bed[1][2] + .06) + .006 * np.sin(uu * 9 + seed) * np.sin(vv * 7)], -1); inside = (abs(cx + uu) < bed[1][0] - .12) & (cy + vv > bed[0][1] + .12); wave = np.array([[noise.noise(Vector((x * 6, y * 6, seed))) for x in u] for y in v])
    P = drape.settle(flat, step, 300, iters=18, scale=1 + .03 * wave, bend=.25, shear=.3, hit=hit, goal=flat, hold=np.where(inside, .04, 0.0), gravity=9); P = drape.blur(P, 1); count[0] = 1407; P = hit(P, P); N = drape.normals(P); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    su, sv = material_spec(mat)["size_m"]; top = bedding.sheet_of("blanket", P + N * thick, u, v, mat, (su, sv)); soft.reduce(top, tris); rim = lambda L: [tuple(q) for q in L]; T = P + N * thick * .5; loop = list(T[0]) + list(T[1:, -1]) + list(T[-1][::-1][1:]) + list(T[::-1][1:-1, 0]); hem = rod("hem", loop[::2], thick * .62, mat, 6, closed=True, role="shell"); world_uv(hem); return join("blanket", [top, hem])


def bedding_two():
    """White comforter, a dark blue plush blanket across the foot, two white pillows, and a small spotted one."""
    from bedding import comforter, headboard, lean, mattress, pillow
    y0, y1 = -1.045, .875; rails = [((s * .79 if s > 0 else -.822, -1.10, .10), (.822 if s > 0 else -.79, .87, .336)) for s in (-1, 1)] + [((-.815, -1.106, .10), (.815, -1.05, .336))]
    m = mattress(y0, y1, "fabric-cotton-white", .47); c = comforter("fabric-cotton-white", 2.02, 1.72, .47, 7500, y0, y1, rails, seed=4, turn=.006, fill=.020); retile(c, (2.02, 1.72)); h = headboard(.885)
    a = pillow("pillow-left", .70, .46, "fabric-cotton-white", 3000, lean(-.39, .690, .735, 46, 2, 1), (m, c, h), seed=1); b = pillow("pillow-right", .70, .46, "fabric-cotton-white", 3000, lean(.38, .690, .735, 46, -3, -2), (m, c, h), seed=2); pillow("pillow-small", .44, .32, "plush-white-spotted", 1600, lean(.02, .47, .70, 40, 4, 2), (m, c, a, b), seed=5, puff=.9, thick=.15); bpy.data.objects.remove(h)
    blanket("plush-navy", .02, -.62, 2.10, .74, c, ((-.79, -1.10, .1), (.79, .9, .575)))


def retile(o, size):
    """The comforter's print covers it once. For a plain cloth its weave is laid out in meters instead."""
    su, sv = material_spec(o.data.materials[0].name)["size_m"]
    for d in o.data.uv_layers[0].data: d.uv = (d.uv[0] * size[0] / su, d.uv[1] * size[1] / sv)


def bedding_three():
    """White quilt over a bed that stands with its left side (-x) at the wall, a pink plush blanket across the foot, two satin pillows, two sherpa cushions behind them."""
    from bedding import comforter, headboard, lean, mattress, pillow
    y0, y1 = -.99, .90; k = .9; m = mattress(y0, y1, "fabric-cotton-white", .47); c = comforter("fabric-quilt-white-rings", 2.36, 1.88, .47, 9000, y0, y1, [((-.76, -1.0, .1), (.76, .9, .3))], seed=6, turn=0.0, fill=.014, slack=.03, shift=.05); retile(c, (2.36, 1.88)); h = headboard(.91)
    a = pillow("cushion-left", .46, .40, "plush-sherpa-cream", 1800, lean(-.46, .80, .76, 66, 2, 3), (m, c, h), seed=3, thick=.16); b = pillow("cushion-right", .46, .40, "plush-sherpa-cream", 1800, lean(.44, .80, .76, 66, -2, -2), (m, c, h), seed=4, thick=.16)
    d = pillow("pillow-left", .68, .46, "fabric-satin-pink", 3200, lean(-.40, .60, .73, 48, 3, -2), (m, c, h, a), seed=1, slack=.045); e = pillow("pillow-right", .68, .46, "fabric-satin-pink", 3200, lean(.36, .59, .73, 47, -4, 2), (m, c, h, b, d), seed=2, slack=.045); bpy.data.objects.remove(h)
    blanket("plush-pink-leopard", .16, -.60, 2.24, .80, c, ((-.765, -1.01, .1), (.765, .9, .565)), seed=8)
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            for v in o.data.vertices: v.co.x = max(v.co.x * k, -.728 - .004 * math.sin(v.co.y * 23) * math.sin(v.co.z * 31))
            o.data.update()


# ---------------------------------------------------------------- bedroom 3

def white_bed():
    """Full size bed in white with an arched headboard of upright slats."""
    X, F, B = .705, -1.01, 1.01; p = []; n = 20; arch = lambda x: .93 + .19 * (1 - (x / X) ** 2); y0, y1 = B - .052, B - .008
    for s in (-1, 1): p.append(box("post", (s * X, B - .060, 0), (s * (X - .058), B, .955), W1, .008)); p.append(box("rail", (s * (X - .004), F + .02, .14), (s * (X - .030), B - .058, .27), W1, .003))
    out = [(X * (2 * i / n - 1), arch(X * (2 * i / n - 1))) for i in range(n + 1)]; p.append(extrude("arch", out + [(x, z - .075) for x, z in out[::-1]], .044, W1, "y", y0, .006)); p.append(box("low", (-X + .05, y0 + .004, .50), (X - .05, y1 - .004, .60), W1, .004))
    for i in range(11): x = -.565 + .113 * i; p.append(box("slat", (x - .024, B - .038, .595), (x + .024, B - .022, arch(x) - .070), W1, .003))
    p.append(box("foot", (-X + .02, F, .14), (X - .02, F + .025, .27), W1, .003)); p += [box("leg", (sx * .66, F + .01, 0), (sx * .60, F + .07, .20), W1, .004) for sx in (-1, 1)]; fuse("bed", p); fuse("slats", [grain(box("slat", (-.675, F + .10 + i * .16, .222), (.675, F + .17 + i * .16, .240), "wood-maple", .002), "x", i) for i in range(12)])


def arched_mirror(W, D, H):
    """White dresser mirror: flat posts, a wide head with a soft arch, a small crown. Stands on the dresser."""
    X, Y = W / 2, D / 2; s_, low, head = .072, .06, .10; p = [box("post", (s * (X - .012), -Y + .004, 0), (s * (X - .012 - s_), Y, H - .026), W1, .003) for s in (-1, 1)]; a = X - .012 - s_; n = 18; arc = [(-a + 2 * a * i / n, H - .026 - head - .012 + .055 * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]
    p.append(extrude("head", [(a, H - .026), (-a, H - .026)] + arc, D - .008, W1, "y", -Y + .006, .002)); p.append(box("low", (-a, -Y + .006, 0), (a, Y, low), W1, .003)); p.append(box("crown", (-X, -Y, H - .026), (X, Y, H), W1, .006)); p.append(box("back", (-a - .02, Y - .008, .02), (a + .02, Y - .002, H - .05), "cardboard-gray", 0)); fuse("frame", p)
    me = bpy.data.meshes.new("mirror"); pts = [(-a, .004, low), (a, .004, low)] + [(x, .004, z) for x, z in arc[::-1]]; me.from_pydata(pts, [], [tuple(range(len(pts)))]); world_uv(add("mirror", me, "mirror-silver", role="mirror"))


def framed_mirror(W, H, rail, mat, D=.022, on_wall=True, tilt=0.0):
    """A flat frame around a mirror. On the wall: origin in the middle of the back. Else it stands, leaning back by tilt degrees, its foot in front."""
    X, Z = W / 2, H / 2; along = {True: "x", False: "z"}; p = [board("rail", (-X, -D, s * Z), (X, 0, s * (Z - rail)), mat, "x", .0025, 4 + s) for s in (-1, 1)] + [board("rail", (s * X, -D + .0004, -Z + rail), (s * (X - rail), 0, Z - rail), mat, "z", .0025, 8 + s) for s in (-1, 1)] + [box("back", (-X + .01, -.006, -Z + .01), (X - .01, -.0005, Z - .01), "cardboard-gray", 0)]; f = fuse("frame", p); a, b = X - rail, Z - rail; me = bpy.data.meshes.new("mirror"); me.from_pydata([(-a, -.010, -b), (a, -.010, -b), (a, -.010, b), (-a, -.010, b)], [], [(0, 1, 2, 3)]); m = add("mirror", me, "mirror-silver", role="mirror"); world_uv(m)
    if not on_wall:
        t = math.radians(tilt); M = Matrix.Rotation(-t, 4, "X") @ Matrix.Translation((0, 0, Z)); deep = D * math.cos(t) + H * math.sin(t)
        for o in (f, m): o.data.transform(M); o.data.update()
        lo = min(v.co.z for v in f.data.vertices); ys = [v.co.y for v in f.data.vertices]; c = (min(ys) + max(ys)) / 2
        for o in (f, m): o.data.transform(Matrix.Translation((0, -c, -lo)))


def pine_desk(W, D, H):
    """A pine top on a thin black steel frame with wire sides."""
    X, Y, t = W / 2, D / 2, .022; p = [board("top", (-X, -Y + D * i / 3 + .0002, H - t), (X, -Y + D * (i + 1) / 3 - .0002, H), "wood-pine-honey", "x", .002, 5 + i * 3) for i in range(3)]; m = []; r = .0095
    for s in (-1, 1):
        x = s * (X - .035); m.append(rod("leg", corner_path([(x, -Y + .03, 0), (x, -Y + .03, H - t - r), (x, Y - .03, H - t - r), (x, Y - .03, 0)], .03, 4), r, STEEL, 10, role="shell")); m.append(rod("tie", [(x, -Y + .03, .12), (x, Y - .03, .12)], .006, STEEL, 8, role="shell")); m += [rod("wire", [(x, -Y + .03 + (D - .06) * i / 7, .12), (x, -Y + .03 + (D - .06) * i / 7, .50)], .0022, STEEL, 5) for i in range(1, 7)] + [rod("wire", [(x, -Y + .03, z), (x, Y - .03, z)], .0022 if z < .5 else .006, STEEL, 6) for z in (.22, .31, .40, .50)]
    m += [rod("tie", [(-X + .035, Y - .03, z), (X - .035, Y - .03, z)], .0075, STEEL, 8, role="shell") for z in (H - t - .03, .30)]; fuse("top", p); fuse("frame", m)


def slat_chair():
    """White chair with wooden slats in the back and a padded cream seat."""
    w, k = W1, "wood-oak-honey"; H, SEAT = .90, .465; X, F, B = .215, -.227, .173; p = []
    for s in (-1, 1): p.append(bar("post", [(s * (X - .018), B + .035, 0), (s * (X - .018), B - .012, .25), (s * (X - .018), B - .016, .45), (s * (X - .020), B + .012, .70), (s * (X - .022), B + .045, H - .02)], [.034] * 5, [.036, .040, .042, .036, .028], w, across=(1, 0, 0), r=.005, corner=2)); p.append(box("leg", (s * X, F, 0), (s * (X - .036), F + .036, .418), w, .004)); p.append(box("apron", (s * (X - .006), F + .036, .365), (s * (X - .026), B - .028, .418), w, .002)); p.append(box("tie", (s * (X - .010), F + .030, .150), (s * (X - .026), B + .002, .178), w, .003))
    p += [box("apron", (-X + .036, F + .006, .365), (X - .036, F + .026, .418), w, .002), box("apron", (-X + .036, B - .034, .365), (X - .036, B - .014, .418), w, .002), box("tie", (-X + .02, -.012, .152), (X - .02, .012, .176), w, .003)]; back = lambda z: float(np.interp(z, (.45, .70, H), (B - .016, B + .012, B + .048)))
    p.append(bar("crest", [(-X + .012, back(.85), .855), (0, back(.85) + .012, .855), (X - .012, back(.85), .855)], .085, .022, w, across=(0, .1, 1), r=.005, corner=2)); p.append(box("low", (-X + .034, back(.52) - .010, .505), (X - .034, back(.52) + .010, .540), w, .003)); q = []
    for i in range(5): x = -.120 + .060 * i; q.append(grain(bar("slat", [(x, back(z) + (.008 if z > .6 else .002), z) for z in (.535, .62, .70, .76, .818)], .034, .010, k if i % 2 == 0 else w, across=(1, 0, 0), r=.002, corner=1), "z", i))
    fuse("chair", p + q); c = cushion("seat", rounded([(-X + .003, F - .008), (X - .003, F - .008), (X - .012, B - .038), (-X + .012, B - .038)], .025), .4185, SEAT, "fabric-linen-cream", edge=.016, crown=.010); c.name = "seat"


def hammock_chair(H=2.467):
    """Cotton hammock chair on a wooden bar. Origin: on the floor under the hook, which is in the ceiling at H."""
    C, R = "fabric-hammock-natural", "fabric-linen-cream"; bar_z = 1.46; hw = .465; top = Vector((0, 0, H - .075)); p = [turned("rose", [(0, H - .012), (.030, H - .012), (.034, H - .006), (.034, H), (0, H)], "steel-brushed", 28), rod("hook", bend([(0, 0, H - .01), (0, 0, H - .03), (.014, 0, H - .044), (0, 0, H - .062), (-.013, 0, H - .048)], 5), .0042, "steel-brushed", 10), rod("ring", [(.013 * math.sin(t), .0, H - .072 + .014 * math.cos(t)) for t in np.linspace(0, 6.0, 16)], .0032, "steel-brushed", 8, closed=True)]
    b = grain(rod("bar", [(x, 0, bar_z) for x in (-.51, -.505, -.25, 0, .25, .505, .51)], [.014, .0175, .0178, .018, .0178, .0175, .014], "wood-maple", 20, role="shell"), "x", 3); ropes = []
    for s in (-1, 1):
        e = Vector((s * hw, 0, bar_z)); ropes.append(rod("rope", [top, top.lerp(e, .5) + Vector((s * -.006, 0, 0)), e + Vector((0, 0, .02))], .0085, R, 10, role="shell")); ropes += [rod("knot", [e + Vector((s * (.012 * i - .030), .0245 * math.cos(t), .0245 * math.sin(t))) for t in np.linspace(0, 5.98, 14)], .0072, R, 7, closed=True, role="shell") for i in range(5)]; ropes.append(rod("wrap", [e + Vector((0, 0, -.018)), e + Vector((0, 0, -.05)), e + Vector((s * -.004, 0, -.10))], [.017, .021, .016], R, 12, role="shell"))
    nu, nv, K = 40, 72, 13; P = []; edge = {-1: [], 1: []}
    def at(u, v):
        a = abs(u); y = -.36 + .74 * v; base = .43 + .50 * max(0, (v - .30) / .70) ** 1.7 + .10 * max(0, (.22 - v) / .22) ** 1.6; w = .36 + .05 * math.sin(v * math.pi); ang = u * math.radians(78); x = w * math.sin(ang) / math.sin(math.radians(78)); z = base + .47 * (1 - math.cos(ang)) * (1 - .25 * v); g = max(0, (a - .45) / .55) ** 1.5; rip = math.cos(2 * math.pi * K * v); n = Vector((-math.sin(ang), 0, math.cos(ang)))
        q = Vector((x, y * (1 - .16 * g) + .02 * g, z)) + n * (g * .013 * rip + .006 * noise.noise(Vector((u * 2.4, v * 7, 1))) + .010 * math.exp(-((u * 2.1) ** 2)) * noise.noise(Vector((u * 9, v * 3, 4)))); q.z -= g * .018 * (.5 - .5 * rip) if a > .9 else 0; return q
    for i in range(nv + 1): P.append([at(2 * j / nu - 1, i / nv) for j in range(nu + 1)])
    cloth = sheet("cloth", P, C, thick=.0028, angle=80); hem = [rod("hem", [r[k] for r in P], .0055, C, 7, role="shell") for k in (0, -1)] + [rod("hem", P[k], .0060, C, 7, role="shell") for k in (0, -1)]
    for s in (-1, 1):
        for k in range(K + 1): v = min(1, k / K); q = at(s, v); e = Vector((s * (hw - .004), .012 * (k / K - .5), bar_z - .10)); ropes.append(rod("string", [q + Vector((0, 0, -.004)), q.lerp(e, .5) + Vector((s * -.004, 0, -.006)), e], .0034, R, 5))
    [world_uv(o) for o in ropes + hem]; fuse("metal", p); fuse("chair", [b, cloth] + hem + ropes)


def storage_bench():
    """Rose velvet storage bench with a tufted lid."""
    V = "velvet-rose"; X, Y = .38, .19; p = [box("body", (-X + .004, -Y + .004, 0), (X - .004, Y - .004, .300), V, .008), tufted("lid", (-X, -Y, .303), (X, Y, .372), .016, V, ([-.285 + .19 * i for i in range(4)], [-.075, .075]), "z", .012, .008, .035)]; fuse("bench", p)


one, two = ("print-small-landscapes", 2.0), ("print-small-landscapes-2", 2.4)
PICS = [(m, box, a) for (m, a), box in ((one, (.012, .40, .02, .81)), (one, (.68, .97, .56, .98)), (two, (.012, .315, .02, .97)), (one, (.43, .65, .56, .85)), (two, (.725, .98, .02, .91)), (two, (.35, .69, .02, .61)), (one, (.78, .92, .02, .46)), (one, (.43, .75, .02, .51)), (one, (.06, .36, .10, .80)))]


def nine_frames():
    """Nine small black frames joined into one, with landscapes. Origin: the middle of the back, on the wall."""
    p = []; q = []; D = .020; cols = ((-.158, ((.165, .10, .145), (0, .145, .10), (-.160, .10, .145))), (0, ((.140, .145, .10), (0, .10, .145), (-.140, .145, .10))), (.158, ((.165, .10, .145), (0, .145, .10), (-.160, .10, .145)))); k = 0
    for x, col in cols:
        for z, w, h in col:
            r = .013
            for lo, hi in (((x - w / 2, -D, z - h / 2), (x + w / 2, 0, z - h / 2 + r)), ((x - w / 2, -D, z + h / 2 - r), (x + w / 2, 0, z + h / 2)), ((x - w / 2, -D, z - h / 2 + r), (x - w / 2 + r, 0, z + h / 2 - r)), ((x + w / 2 - r, -D, z - h / 2 + r), (x + w / 2, 0, z + h / 2 - r))): p.append(box("rail", lo, hi, "paint-black-wood", .0018))
            a, b = w / 2 - r, h / 2 - r; mat, (u0, u1, t0, t1), aspect = PICS[k]; me = bpy.data.meshes.new("picture"); me.from_pydata([(x - a, -.010, z - b), (x + a, -.010, z - b), (x + a, -.010, z + b), (x - a, -.010, z + b)], [], [(0, 1, 2, 3)]); l = me.uv_layers.new(name="UVMap")
            have = (u1 - u0) * aspect / (t1 - t0); want = a / b; cu, cv = (u0 + u1) / 2, 1 - (t0 + t1) / 2; du, dv = (u1 - u0) / 2 * min(1, want / have), (t1 - t0) / 2 * min(1, have / want)
            for i, t in enumerate(((cu - du, cv - dv), (cu + du, cv - dv), (cu + du, cv + dv), (cu - du, cv + dv))): l.data[i].uv = t
            q.append(add("picture", me, mat, role="dynamic")); k += 1
    p.append(box("back", (-.21, -.004, -.21), (.21, -.0005, .21), "backing-black", 0)); [world_uv(x) for x in p]; o = join("art", p + q); o["role"] = "shell"


def bulb_mirror():
    """Makeup mirror with round bulbs on a white stand. The bulbs stay dark."""
    W, H = .31, .42; X = W / 2; p = [box("base", (-X - .012, -.055, 0), (X + .012, .055, .014), W1, .004)] + [box("arm", (s * (X + .012), -.010, .012), (s * (X + .003), .012, .24), W1, .002) for s in (-1, 1)]; q = [box("frame", (-X, -.006, 0), (X, .014, H), W1, .004)]; bulbs = [(sx * (X - .024), z) for sx in (-1, 1) for z in (.045, .155, .265, .375)] + [(0, .395)]; q += [place(turned("bulb", [(.0165, 0), (.0185, .005), (.0175, .013), (.012, .019), (0, .0215)], "porcelain-white", 18), (x, -.007, z), (0, -1, 0)) for x, z in bulbs]
    a, z0, z1 = X - .052, .028, H - .052; me = bpy.data.meshes.new("mirror"); me.from_pydata([(-a, -.0068, z0), (a, -.0068, z0), (a, -.0068, z1), (-a, -.0068, z1)], [], [(0, 1, 2, 3)]); m = add("mirror", me, "mirror-silver", role="mirror"); world_uv(m); M = Matrix.Translation((0, 0, .030)) @ Matrix.Rotation(math.radians(-9), 4, "X"); [o.data.transform(M) for o in q + [m]]; fuse("stand", p + q)


def small_tv(W=.56, H=.345):
    k, g = "plastic-black-matte", "plastic-black-gloss"; X, z0, b = W / 2, .050, .018; me = bpy.data.meshes.new("screen"); me.from_pydata([(-X + b, -.0055, z0 + b), (X - b, -.0055, z0 + b), (X - b, -.0055, z0 + H - b), (-X + b, -.0055, z0 + H - b)], [], [(0, 1, 2, 3)]); l = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): l.data[i].uv = c
    add("screen", me, "screen-black-gloss", role="dynamic"); p = [box("bezel", lo, hi, g, .003) for lo, hi in (((-X, -.010, z0), (X, .012, z0 + b)), ((-X, -.010, z0 + H - b), (X, .012, z0 + H)), ((-X, -.010, z0 + b), (-X + b, .012, z0 + H - b)), ((X - b, -.010, z0 + b), (X, .012, z0 + H - b)))]
    p += [box("body", (-X + .004, .002, z0 + .004), (X - .004, .028, z0 + H - .004), k, .006), box("hump", (-.18, .026, z0 + .04), (.18, .052, z0 + .24), k, .010), box("neck", (-.045, .0, .010), (.045, .022, z0 + .05), g, .005), prism("foot", [(0, .135, .088), (.004, .137, .090), (.010, .134, .087), (.013, .120, .075)], g, .03, 5)]; fuse("tv", p)


def suitcase_player():
    """A small record player closed up in a white case with a black handle and brass locks."""
    W, D, H = .36, .27, .125; p = [prism("case", [(0, W / 2 - .003, D / 2 - .003, .016), (.003, W / 2, D / 2, .018), (.078, W / 2, D / 2, .018), (.0785, W / 2 - .002, D / 2 - .002, .017), (.0805, W / 2 - .002, D / 2 - .002, .017), (.081, W / 2, D / 2, .018), (H - .003, W / 2, D / 2, .018), (H, W / 2 - .003, D / 2 - .003, .016)], "paint-e9e6de", .018, 5)]
    p += [box("lock", (x - .013, -D / 2 - .004, .062), (x + .013, -D / 2 + .002, .096), "metal-brass-polished", .0015, role="dynamic") for x in (-.12, .12)] + [box("corner", (sx * (W / 2 + .0012), sy * (D / 2 + .0012), z), (sx * (W / 2 - .022), sy * (D / 2 - .022), z + .020), "metal-brass-polished", .006, role="dynamic") for sx in (-1, 1) for sy in (-1, 1) for z in (-.0006, H - .0194)]
    p.append(bar("handle", bend([(-.052, -D / 2, .070), (-.048, -D / 2 - .020, .066), (0, -D / 2 - .026, .060), (.048, -D / 2 - .020, .066), (.052, -D / 2, .070)], 5), .018, .009, "leather-black", across=(0, .2, 1), r=.003, corner=2, role="dynamic")); fuse("case", p)


def star_light():
    """A marquee star of galvanized steel with small clear bulbs, where the real one is a letter."""
    n = 5; R, r = .125, .058; pts = [(math.sin(math.pi * i / n) * (r if i % 2 else R), math.cos(math.pi * i / n) * (r if i % 2 else R)) for i in range(2 * n)]; low = min(z for _, z in pts); pts = [(x, z - low) for x, z in pts]; p = [extrude("back", pts[::-1], .003, "steel-galvanized", "y", .018, 0)]
    for a, b in zip(pts, pts[1:] + pts[:1]): d = Vector((b[0] - a[0], 0, b[1] - a[1])); m = Vector((a[0] + b[0], 0, a[1] + b[1])) / 2; q = box("wall", (-d.length / 2 - .001, -.022, -.0012), (d.length / 2 + .001, .021, .0012), "steel-galvanized", 0); q.data.transform(Matrix.Translation(m) @ Matrix.Rotation(-math.atan2(d.z, d.x), 4, "Y")); p.append(q)
    c = -low; p += [place(turned("bulb", [(.006, 0), (.0085, .006), (.0095, .012), (.007, .018), (0, .0205)], "porcelain-white", 14), (x, .018, z), (0, -1, 0)) for x, z in [(0, c)] + [(math.sin(2 * math.pi * i / 5) * q, c + math.cos(2 * math.pi * i / 5) * q) for i in range(5) for q in (.045, .088)]]; fuse("star", p)


def plush_dog():
    """A big round cushion dog, cream with rosy clouds, one brown ear. An own design."""
    from plush import ball, bead, grow, on, patch
    M = "plush-rosy-cloud"; b = grow("body", [((0, 0, .175), (.185, .165, .172)), ((0, .01, .08), (.150, .140, .080))], M, 6000, voxel=.0075, soften=10, bumpy=.004, scale=12, seams=((0, 0, .0025),), flat=.012); p = []; f = Vector((0, -1, .12))
    for s, m in ((-1, "plush-brown"), (1, "plush-white")): p.append(ball("ear", (s * .150, -.015, .300), (.062, .024, .075), m, (8, s * 38, 0)))
    h, n = on(b, (0, 0, .165), f); p.append(ball("muzzle", h + n * .004, (.060, .034, .042), "plush-white")); p.append(ball("nose", h + n * .040 + Vector((0, 0, .018)), (.017, .010, .011), "plastic-black-gloss"))
    for s in (-1, 1): h, n = on(b, (s * .078, 0, .215), (s * .35, -1, .1)); p.append(bead(h + n * .001, n, .013)); h, n = on(b, (s * .085, 0, .035), (s * .3, -1, -.1)); p.append(ball("paw", h, (.040, .045, .030), "plush-white", (0, 0, s * 15)))
    fuse("details", p); ground_all()


def plush_bear():
    """A small brown teddy that sits. An own design."""
    from plush import ball, bead, grow, on
    M = "plush-brown"; b = grow("body", [((0, 0, .065), (.056, .050, .062)), ((0, -.006, .158), (.052, .047, .047)), ((0, 0, .115), (.034, .032, .03))], M, 3600, voxel=.0042, soften=7, bumpy=.002, scale=34, flat=.006); p = []
    for s in (-1, 1): p += [ball("ear", (s * .042, .004, .200), (.018, .010, .018), M, (0, s * 20, 0)), ball("arm", (s * .058, -.022, .085), (.017, .019, .040), M, (38, s * -24, 0)), ball("leg", (s * .042, -.060, .022), (.022, .044, .021), M, (0, 0, s * 16)), ball("sole", (s * .055, -.101, .023), (.016, .006, .017), "plush-tan-long", (0, 0, s * 16))]; h, n = on(b, (s * .019, 0, .170), (s * .2, -1, .1)); p.append(bead(h, n, .0045))
    h, n = on(b, (0, 0, .150), (0, -1, 0)); p += [ball("muzzle", h, (.021, .017, .016), "plush-tan-long"), ball("nose", h + Vector((0, -.017, .006)), (.0065, .004, .0045), "plastic-black-gloss")]; fuse("details", p); ground_all()


def plush_fluffy():
    """A big tan bear, lying back in the hammock. An own design."""
    from plush import ball, bead, grow, on
    M = "plush-tan-long"; b = grow("body", [((0, .02, .15), (.130, .115, .145)), ((0, -.01, .335), (.105, .095, .095)), ((0, .01, .25), (.08, .075, .06))], M, 6500, voxel=.0072, soften=6, bumpy=.007, scale=22, flat=.010); p = []
    for s in (-1, 1): p += [ball("ear", (s * .083, .01, .418), (.036, .020, .036), M, (0, s * 18, 0)), ball("arm", (s * .130, -.05, .200), (.038, .042, .085), M, (40, s * -26, 0)), ball("leg", (s * .090, -.125, .048), (.047, .095, .046), M, (0, 0, s * 17))]; h, n = on(b, (s * .040, 0, .355), (s * .2, -1, .1)); p.append(bead(h, n, .009))
    h, n = on(b, (0, 0, .318), (0, -1, 0)); p += [ball("muzzle", h, (.044, .034, .033), "plush-sherpa-cream"), ball("nose", h + Vector((0, -.035, .012)), (.013, .008, .009), "plastic-black-gloss")]; fuse("details", p); ground_all()


def ground_all():
    M = [o for o in bpy.data.objects if o.type == "MESH"]; P = np.array([v.co for o in M for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); [o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))) for o in M]


# ---------------------------------------------------------------- closets and bath

def rod_shelf(w):
    import sys; sys.path.insert(0, str(ROOT / "assets/closet-kit")); from things import rod_shelf as f; f(w)


def panel_door(p, bd, F, x0, x1, z0, z1, s, r=.055):
    """The parts of a cabinet door with a flat panel in a frame, on a cabinet whose front is at y=F. bd: makes a board of its wood."""
    y = F - .020; p.extend([bd("d", (x0, y, z0), (x0 + r, y + .019, z1), "z", s), bd("d", (x1 - r, y, z0), (x1, y + .019, z1), "z", s + 1), bd("d", (x0 + r, y, z0), (x1 - r, y + .019, z0 + r), "x", s + 2), bd("d", (x0 + r, y, z1 - r), (x1 - r, y + .019, z1), "x", s + 3), bd("panel", (x0 + r - .002, y + .009, z0 + r - .002), (x1 - r + .002, y + .016, z1 - r + .002), "z", s + 4, 0)])


def stone_top(outer, SX, cy, Z, H):
    """A counter of pale stone with this outline and a hole for basin()."""
    import bathkit as bk; hole = bk.rrect(.43, .29, .035, 5, SX, cy)
    way = lambda p: math.atan2(p[1] - cy, p[0] - SX); near = lambda u, v: abs((u - v + math.pi) % (2 * math.pi) - math.pi); rim = []      # the outline gets as many points as the hole, each one straight outside of its partner, and the corners at the nearest one
    for x, y in hole:
        dx, dy = x - SX, y - cy; far = min(((ax - SX) * (by - ay) - (ay - cy) * (bx - ax)) / k for (ax, ay), (bx, by) in zip(outer, outer[1:] + outer[:1]) if abs(k := dx * (by - ay) - dy * (bx - ax)) > 1e-9 and ((ax - SX) * (by - ay) - (ay - cy) * (bx - ax)) / k > 0); rim.append((SX + dx * far, cy + dy * far))
    for c_ in outer: free = min(range(len(hole)), key=lambda i: near(way(hole[i]), way(c_)) if rim[i] not in outer else 9); rim[free] = c_
    turn = way(hole[0]) - .12; rim.sort(key=lambda p: (way(p) - turn) % (2 * math.pi))
    top = bk.slab("top", rim, [hole], Z, H, "quartz-white-veined", ease=.0022, bottom=True); world_uv(top); return top


def open_back(o, way):
    """Takes away the side of a piece that nobody sees, against the wall. way: where that wall is."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); n = Vector((*way, 0)).normalized(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(n) > .99], context="FACES"); bm.to_mesh(o.data); bm.free(); world_uv(o)


def basin(SX, cy, Z):
    """The undermount basin with its drain."""
    import bathkit as bk
    R = [(bk.rrect(.45, .31, .045, 6, SX, cy), Z - .001), (bk.rrect(.436, .296, .040, 6, SX, cy), Z - .001), (bk.rrect(.432, .292, .040, 6, SX, cy), Z - .004), (bk.rrect(.424, .284, .042, 6, SX, cy), Z - .060), (bk.rrect(.400, .262, .050, 6, SX, cy), Z - .115), (bk.rrect(.340, .210, .060, 6, SX, cy), Z - .134), (bk.rrect(.20, .13, .05, 6, SX, cy), Z - .140), (bk.rrect(.046, .046, .022, 6, SX, cy), Z - .143)]
    b = bk.loft("basin", [bk.lay(a, z) for a, z in R], "porcelain-white", angle=70)
    if sum(f.normal.z * f.area for f in b.data.polygons if f.center.z < Z - .12) < 0: b.data.flip_normals()
    d = turned("drain", [(0, Z - .137), (.012, Z - .137), (.017, Z - .139), (.0225, Z - .1405), (.0235, Z - .143), (.0225, Z - .146), (0, Z - .146)], "metal-nickel-brushed", 28); d.data.transform(Matrix.Translation((SX, cy, 0)))


def oak_vanity():
    """Built-in maple vanity: drawers, two doors under the basin, more drawers, and a door, between two walls. Its pale stone top has an undermount basin and runs into a slanted corner at the right end.
    The wall is at y=0. The faucet stands at (SX, -.078) on z=.87."""
    import bathkit as bk
    O = "wood-maple-cinnamon"; L, D, H, t = .8965, .560, .87, .030; SX = -.340; CUT = .2775; F = -D + .026; Z = H - t; p = []; q = []; bd = lambda n, lo, hi, al, s, b=.0015: board(n, lo, hi, O, al, b, s)
    x0, a, b, c, x1 = -L + .002, -.655, -.025, .345, L - .002      # where one front ends and the next begins
    p += [bd("stile", (x - .020 if 0 < k < 4 else x if k == 0 else x - .036, F, .10), (x + .020 if 0 < k < 4 else x + .036 if k == 0 else x, F + .018, Z), "z", 5 + k) for k, x in enumerate((x0, a, b, c, x1))]
    p += [bd("rail", (x0, F + .0004, z), (x1, F + .018, z + .030), "x", 11 + k) for k, z in enumerate((.10, Z - .030))] + [bd("kick", (x0, F + .060, 0), (x1 - .070, F + .075, .10), "x", 14), box("inside", (x0, F + .019, .10), (x1 - .02, F + .024, Z - .001), "wood-brown-black", 0), bd("bottom", (x0, F + .004, .10), (x1 - .070, F + .075, .108), "x", 15)]
    def pull(x, z, up):
        h, y = .045, F - .019; k = [(-h, 0), (-h * .9, .027), (0, .031), (h * .9, .027), (h, 0)]; q.append(rod("pull", bend([(x, y - d, z + u) if up else (x + u, y - d, z) for u, d in k], 4), .005, "metal-nickel-brushed", 10))
    door = lambda x0, x1, z0, z1, s: panel_door(p, bd, F, x0, x1, z0, z1, s)
    def drawer(x0, x1, z0, z1, s): p.append(bd("drawer", (x0, F - .020, z0), (x1, F - .001, z1), "x", s, .003)); pull((x0 + x1) / 2, (z0 + z1) / 2, False)
    m = (a + b) / 2; top = Z - .008; door(a + .008, m - .0015, .115, top, 20); door(m + .0015, b - .008, .115, top, 30); pull(m - .035, .66, True); pull(m + .035, .66, True)
    for k, (u, w) in enumerate(((x0 + .012, a - .008), (b + .008, c - .008))):
        for n, (z0, z1) in enumerate(((.690, top), (.408, .680), (.115, .398))): drawer(u, w, z0, z1, 40 + k * 10 + n * 3)
    door(c + .008, x1 - .012, .115, top, 70); pull(c + .043, .66, True); fuse("cabinet", p); fuse("pulls", q)
    S = "quartz-white-veined"; cy = -.300; g = .0035; e = L - g;      # clear of the walls: whatever reaches into them catches light from the next room
    outer = [(-e, -D), (e, -D), (e, -.534 - g), (CUT, -g), (-e, -g)]
    top = stone_top(outer, SX, cy, Z, H)
    s = [box("splash", (-e, -.020, H - .0005), (CUT - .008, -g, H + .10), S, .002), box("splash", (-e, -D + .004, H - .0005), (-e + .020, -.0205, H + .10), S, .002)]; n = math.hypot(L - CUT, .534); r = box("splash", (.002, -.020, H - .0005), (n - .004, -g, H + .10), S, .002); r.data.transform(Matrix.Translation((CUT, 0, 0)) @ Matrix.Rotation(math.atan2(-.534, L - CUT), 4, "Z")); s.append(r)
    for o, back in zip(s, ((0, 1), (-1, 0), (.534, L - CUT))): open_back(o, back)
    fuse("counter", [top] + s)
    basin(SX, cy, Z)


def oak_vanity_small():
    """Built-in maple vanity for a narrow room: two doors with round knobs under a plain front, and a pale stone top from wall to wall. The wall is at y=0. The faucet stands at (0, -.078) on z=.87."""
    O = "wood-maple-cinnamon"; L, D, H, t = .4845, .560, .87, .030; F = -D + .026; Z = H - t; p = []; bd = lambda n, lo, hi, al, s, b=.0015: board(n, lo, hi, O, al, b, s); x = L - .004
    p += [bd("stile", (-x, F, .10), (-x + .036, F + .018, Z), "z", 5), bd("stile", (x - .036, F, .10), (x, F + .018, Z), "z", 6), bd("stile", (-.020, F, .10), (.020, F + .018, .66), "z", 7)]
    p += [bd("rail", (-x, F + .0004, a), (x, F + .018, a + .030), "x", 11 + k) for k, a in enumerate((.10, .650, Z - .030))] + [bd("kick", (-x, F + .060, 0), (x, F + .075, .10), "x", 14), box("inside", (-x, F + .019, .10), (x, F + .024, Z - .001), "wood-brown-black", 0), bd("bottom", (-x, F + .004, .10), (x, F + .075, .108), "x", 15), bd("front", (-x + .010, F - .020, .672), (x - .010, F - .001, Z - .008), "x", 40, .003)]
    panel_door(p, bd, F, -x + .010, -.0015, .115, .660, 20); panel_door(p, bd, F, .0015, x - .010, .115, .660, 30); fuse("cabinet", p)
    fuse("knobs", [place(turned("knob", [(0, 0), (.0065, 0), (.0060, .010), (.0085, .015), (.0145, .019), (.0155, .024), (.0125, .029), (0, .031)], "metal-nickel-brushed", 24), (k * .030, F - .020, .575), (0, -1, 0)) for k in (-1, 1)])
    S = "quartz-white-veined"; cy = -.300; g = .0035; e = L - g; top = stone_top([(-e, -D), (e, -D), (e, -g), (-e, -g)], 0, cy, Z, H)
    s = [box("splash", (-e, -.020, H - .0005), (e, -g, H + .10), S, .002), box("splash", (e - .020, -D + .004, H - .0005), (e, -.0205, H + .10), S, .002)]
    for o, way in zip(s, ((0, 1), (1, 0))): open_back(o, way)
    fuse("counter", [top] + s); basin(0, cy, Z)


def wall_cloth(mat, W, H):
    """A thin printed cloth held by pins at the upper corners and the middle, with soft folds. Origin: middle of the back, on the wall."""
    n, m = 44, 40; P = []; U = []
    for i in range(m + 1):
        v = i / m; r = []; t = []
        for j in range(n + 1):
            u = j / n; pins = min(abs(u - q) for q in (0, .5, 1)); hang = v; sag = -.014 * math.sin(math.pi * ((u * 2) % 1)) ** 2 * hang ** 6; y = .004 + .010 * hang * (.5 + .5 * math.sin(math.pi * ((u * 2) % 1))) * .5 + .006 * (1 - hang) * (1 + math.sin(u * 13 + v * 2)) + .003 * (1 + noise.noise(Vector((u * 5, v * 3, 2)))); x = (u - .5) * W * (1 - .006 * math.sin(math.pi * v)); r.append(Vector((x, -y, (v - .5) * H + sag))); t.append((u, v))
        P.append(r); U.append(t)
    front = grid("cloth", P, mat, U); hem = [rod("hem", q, .0014, "paint-e6e5e0", 4, role="shell") for q in ([r[0] for r in P], [r[-1] for r in P], P[0], P[-1])]; pins = [place(turned("pin", [(0, 0), (.004, 0), (.0055, .003), (.004, .006), (0, .007)], "plastic-white", 12), (x * (W / 2 - .012), -.007, H / 2 - .012), (0, -1, 0)) for x in (-1, 0, 1)]; j = fuse("cloth", [front] + hem + pins); return j
