"""A ride-on lawn tractor of no particular make: bright green hood and fenders, yellow rims, seat, and side stripe, black trim. Front to -Y, so the driver's left is +x. Everything that moves is its own object, with
its pivot where the real one is: four wheels, two steering knuckles that carry the front wheels, steering wheel, deck, lift lever, two pedals, and seat."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from kit import *

GREEN, YELLOW, SILVER, GRAY, BLACK, SATIN, RUB, VINYL, STEEL = "paint-tractor-green", "paint-tractor-yellow", "paint-rim-silver", "paint-deck-gray", "plastic-black-matte", "plastic-black-satin", "rubber-black", "vinyl-yellow", "steel-brushed"; TAU = 2 * math.pi
REAR, FRONT = 0.50, -0.67                                       # axles


def at_x(o, x, flip=False):                                     # a part turned around Z becomes one turned around X
    return shift(o, (x, 0, 0), Matrix.Rotation(-math.pi / 2 if flip else math.pi / 2, 4, "Y"))


def loft(name, rows, mats, closed=False, skip=(), index=None, angle=35, thick=0.0, role="shell", caps=False, out=None):
    """A skin over rows of points. index(j, i) picks the material, skip leaves holes. thick gives it an inside, shifted along the normals."""
    m = len(rows[0]); V = [Vector(p) for r in rows for p in r]; n = len(rows); F, K = [], []
    for j in range(n - 1):
        for i in range(m if closed else m - 1):
            if (j, i) in skip: continue
            F.append((j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i)); K.append(index(j, i) if index else 0)
    if caps: F += [tuple(range(m))[::-1], tuple((n - 1) * m + i for i in range(m))]; K += [0, 0]
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f, k in zip(F, K):
        q = bm.faces.new([vs[i] for i in dict.fromkeys(f)]) if len(set(f)) > 2 else None
        if q: q.material_index = k
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    if closed and caps: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mats, role=role)
    if out is not None:                                         # make sure it looks outward: out(center) is a direction
        s = sum(p.normal.dot(out(p.center)) * p.area for p in me.polygons)
        if s < 0: me.flip_normals()
    if thick: q = o.modifiers.new("s", "SOLIDIFY"); q.thickness = thick; q.offset = -1; apply(o)
    smooth(o, angle); world_uv(o); return o


# ---------------------------------------------------------------- wheels

def tire(R, W, r, tread, across, seed):
    """Turf tire around Z: rounded shoulders, staggered low blocks, bead against the rim."""
    d = 0.007; b = R - d; prof = [(r + .004, -W * .38), (r + .016, -W * .43), (r + .30 * (b - r), -W * .495), (r + .60 * (b - r), -W * .500), (b - .024, -W * .475), (b - .008, -W * .425), (b, -W * .34), (b + .0015, 0)]; prof = prof + [(q, -z) for q, z in prof[:-1][::-1]]; o = lathe("tire", prof, RUB, segments=36, role="dynamic"); smooth(o, 60); V, F = [], []
    surf = lambda z: b + .0015 - max(0, abs(z) - W * .30) ** 1.7 * 1.9
    for k in range(tread):
        for j in range(across):
            z0 = (j + .5) / across - .5; a0 = (k + (.5 if j % 2 else 0)) / tread * TAU; h = W * .86 / across * .40; w = TAU / tread * .36; z = z0 * W * .90; sl = .18 * w * (1 if j % 2 else -1); q = []
            for out, g in ((0, 1.0), (d, .84)):
                for sa, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): a = a0 + sa * w * g + sl * sz; zz = z + sz * h * g; rr = surf(zz) - .002 + (out + .002 if out else 0); q.append((rr * math.cos(a), rr * math.sin(a), zz))
            i = len(V); V += q; F += [(i + 4, i + 5, i + 6, i + 7)] + [(i + c, i + (c + 1) % 4, i + 4 + (c + 1) % 4, i + 4 + c) for c in range(4)]
    t = mesh_from("tread", V, F, RUB, role="dynamic", angle=25, fix=False); me = t.data
    if sum(p.normal.dot(Vector((p.center.x, p.center.y, 0))) for p in me.polygons) < 0: me.flip_normals()
    for e in (-1, 1): ring = lathe("ring", [(r + .55 * (b - r), W * .4995), (r + .55 * (b - r) + .002, W * .5045), (r + .55 * (b - r) + .005, W * .4998)], RUB, segments=36, role="dynamic"); shift(ring, M=Matrix.Rotation(0 if e > 0 else math.pi, 4, "X")); t = join("tread", [t, ring])
    return [o, t]


def wheel(name, at, R, W, r, outer, tread, across, parent=None):
    """outer: +1 when its outside looks to +x."""
    P = tire(R, W, r, tread, across, 1); dish = [(r + .007, W * .400), (r + .0085, W * .432), (r + .002, W * .440), (r - .006, W * .425), (r - .010, W * .36), (r - .016, W * .22), (r - .030, W * .17), (r * .62, W * .185), (r * .50, W * .22), (r * .36, W * .225), (r * .34, W * .215), (0, W * .213)]
    rim = lathe("rim", dish, YELLOW, segments=32, role="dynamic"); smooth(rim, 40); back = lathe("back", [(0, -W * .12), (r * .5, -W * .12), (r - .016, -W * .20), (r - .010, -W * .36), (r - .004, -W * .425), (r + .0085, -W * .432), (r + .007, -W * .400)], YELLOW, segments=20, role="dynamic"); smooth(back, 40); P += [rim, back]
    cap = lathe("cap", [(0, W * .213 + .022), (.016, W * .213 + .021), (.0215, W * .213 + .016), (.023, W * .213)], SATIN, segments=20, role="dynamic"); smooth(cap, 50); P.append(cap)
    for k in range(5): a = k * TAU / 5 + .3; P.append(bolt((math.cos(a) * r * .43, math.sin(a) * r * .43, W * .222), (0, 0, 1), .0085, "steel-galvanized", False, True, "dynamic"))
    P.append(shift(pipe("valve", [(0, 0, 0), (0, 0, .020), (0, 0, .026)], [.0048, .0040, .0030], RUB, 8, "dynamic"), (r * .84, 0, W * .19)))
    o = fuse(name, P); o["role"] = "dynamic"; at_x(o, 0, outer < 0)
    if parent: o.parent = parent; o.location = Vector(at) - parent.location
    else: o.location = at
    return o


# ---------------------------------------------------------------- body

def hood():
    ys = [-.205, -.215, -.300, -.372, -.420, -.468, -.516, -.564, -.612, -.660, -.735, -.795, -.840, -.868, -.882]; rows = []; prof = []
    for y in ys:
        q = (y + .205) / -.677; nose = max(0.0, (q - .72) / .28); top_ = .885 - .060 * q - .040 * q * q - .105 * nose ** 2.2; w = .262 - .012 * q - .050 * nose ** 2.4; lean = .012; half = []
        zs = [.420, .440, .498, .514, .530, .546, .562, .578, .594, .610, .626, .668, .676, .700, .708]; sh = top_ - .098
        for z in zs: half.append((w - lean * (.71 - z) / .3 * -.4, .42 + (z - .42) * (sh - .42) / (.708 - .42)))
        for k in range(1, 10): a = k / 10 * math.pi / 2; half.append((w * math.cos(a) ** .52, sh + .098 * math.sin(a) ** .80))
        full = [(x, y, z) for x, z in half] + [(0, y, top_ + .0005)] + [(-x, y, z) for x, z in half[::-1]]; rows.append(full)
    n = len(rows[0]); side = 15; louver = lambda j, i: 3 <= j <= 8 and (2 <= i <= 9 or 2 <= n - 2 - i <= 9); skip = {(j, i) for j in range(len(ys) - 1) for i in range(n - 1) if louver(j, i)}
    stripe = lambda j, i: 0 if j > 11 else 1 if i in (12, 13, n - 14, n - 15) else 2 if i in (11, n - 13) else 0; P = [loft("hood", rows, [GREEN, YELLOW, SATIN], skip=skip, index=stripe, angle=30, thick=.003, out=lambda c: Vector((c.x, 0, c.z - .6)))]
    for e in (0, 1):                                            # louvers: a sunk black field with six slats
        g = lambda j, i: Vector(rows[j][i if e == 0 else n - 1 - i]); s = 1 if e == 0 else -1; a, b = 3, 9; lo, hi = 2, 10; ring = [g(j, lo) for j in range(a, b + 1)] + [g(b, i) for i in range(lo + 1, hi + 1)] + [g(j, hi) for j in range(b - 1, a - 1, -1)] + [g(a, i) for i in range(hi - 1, lo, -1)]
        inn = [p + Vector((-s * .022, 0, 0)) for p in ring]; m = len(ring); P.append(mesh_from("well", ring + inn, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [tuple(m + i for i in range(m))], BLACK, angle=30)); me = P[-1].data
        if sum(q.normal.dot(Vector((s, 0, 0))) * q.area for q in me.polygons) < 0: me.flip_normals()
        z0, z1 = g(a, lo).z, g(a, hi).z
        for k in range(6):
            t = (k + .5) / 6; A, B = g(a, lo).lerp(g(a, hi), t), g(b, lo).lerp(g(b, hi), t); h = (z1 - z0) / 6; V = []
            for p in (A, B): V += [p + Vector((s * .0018, 0, -h * .32)), p + Vector((s * .0010, 0, -h * .16)), p + Vector((-s * .0185, 0, h * .40)), p + Vector((-s * .0200, 0, h * .28))]
            P.append(mesh_from("slat", V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)], GREEN, angle=30, fix=True))
    front = rows[-1]; zc = lambda p: p[2]; edge = [Vector(p) for p in front]                                          # the nose: a black grille with bars, a lamp at each side
    c = Vector((0, -.882, .55)); ring2 = [Vector((p.x * .965, -.8855, .42 + (p.z - .42) * .975 + .003)) for p in edge]; ring3 = [Vector((p.x * .935, -.8800, .42 + (p.z - .42) * .950 + .007)) for p in edge]; m = len(edge)
    P.append(mesh_from("lip", edge + ring2 + ring3, [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in (0, 1) for i in range(m)], GREEN, angle=50)); me = P[-1].data
    if sum(q.normal.y * q.area for q in me.polygons) > 0: me.flip_normals()
    P.append(mesh_from("grille", [Vector((p.x, -.872, p.z)) for p in ring3], [tuple(range(m))], "backing-black")); me = P[-1].data
    if me.polygons[0].normal.y > 0: me.flip_normals()
    def wide(z):                                                # half width of the opening at a height
        R = sorted(((p.z, p.x) for p in ring3 if p.x > 0)); z = min(max(z, R[0][0]), R[-1][0]); return next(b[1] if b[0] == a[0] else a[1] + (b[1] - a[1]) * (z - a[0]) / (b[0] - a[0]) for a, b in zip(R, R[1:]) if a[0] <= z <= b[0])
    for k in range(8): z = .444 + k * .0290; w = wide(z + .004) - .003; w = .098 if .475 < z < .60 else w; P.append(prism("bar", [(-.8885, z - .0045), (-.8885, z + .0035), (-.8745, z + .0085), (-.8745, z + .0005)], -w, w, "x", SATIN, .0012, 1))
    for e in (-1, 1):
        x = e * .150; z = .536; bez = [(x + .046 * math.copysign(abs(math.cos(a)) ** .62, math.cos(a)), z + .052 * math.copysign(abs(math.sin(a)) ** .62, math.sin(a))) for a in (TAU * i / 28 for i in range(28))]; inn = [(x + (p - x) * .84, z + (q - z) * .86) for p, q in bez]; deep = [(x + (p - x) * .62, z + (q - z) * .64) for p, q in bez]; V = [(p, -.8900, q) for p, q in bez] + [(p, -.8915, q) for p, q in inn] + [(p, -.8750, q) for p, q in deep] + [(p, -.870, q) for p, q in bez]; m = 28
        P.append(mesh_from("bezel", V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [(3 * m + i, 3 * m + (i + 1) % m, (i + 1) % m, i) for i in range(m)], SATIN, fix=True)); P.append(mesh_from("reflector", V[m:3 * m], [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [tuple(m + i for i in range(m))], SILVER, angle=60, fix=True)); me = P[-1].data
        if me.polygons[-1].normal.y > 0: me.flip_normals()
        P.append(shift(lathe("bulb", [(0, .013), (.0045, .0118), (.0075, .007), (.0080, 0)], "lens-acrylic-white", segments=16), (x, -.8752, z), Matrix.Rotation(math.pi / 2, 4, "X"))); q = mesh_from("mower-lamp-glass", [(p, -.8895, r) for p, r in inn], [tuple(range(m))], "glass-clear", role="glass"); q.name = f"mower-lamp-glass-{'left' if e > 0 else 'right'}"
        if q.data.polygons[0].normal.y > 0: q.data.flip_normals()
    P.append(prism("chin", [(-.905, .372), (-.905, .405), (-.886, .424), (-.790, .424), (-.760, .372)], -.232, .232, "x", SATIN, .008, 3)); P.append(box("apron", (-.248, -.80, .330), (.248, -.215, .425), GRAY, bevel=.006))
    bar = round_corners([(-.170, -.72, .335), (-.200, -.860, .325), (-.180, -.905, .330), (.180, -.905, .330), (.200, -.860, .325), (.170, -.72, .335)], .05, 5); P.append(pipe("bumper", bar, .0140, SATIN, 14)); P += [pipe("bumper-post", [(x, -.905, .330), (x, -.900, .392)], .0095, SATIN, 10) for x in (-.10, .10)]
    P.append(shift(pipe("latch", [(0, 0, 0), (0, 0, .012)], .010, SATIN, 14), (0, -.225, .882))); fuse("mower-hood", P)


def dash():
    """Dashboard with a gauge, key, throttle, and the steering column."""
    prof = [(-.204, .335), (-.204, .905), (-.165, .938), (-.120, .930), (.018, .859), (.012, .820), (-.050, .640), (-.062, .335)]; prof = [(p.x, p.y) for p in round_corners([(a, b, 0) for a, b in prof], .035, 3, closed=True)]; P = [prism("dash", prof, -.255, .255, "x", BLACK, .006, 2)]; n = Vector((0, .068, .132)).normalized(); t = Vector((0, .132, -.068)).normalized(); mid = Vector((0, -.054, .896)); M = lambda x, v: Matrix.Translation(mid + X * x + t * v + n * .0002) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4()
    put = lambda o, x, v: (shift(o, M=M(x, v)), P.append(o)); put(lathe("bezel", [(.0270, .0035), (.0290, .0065), (.0325, .0060), (.0340, 0)], SATIN, segments=32), -.165, 0); put(lathe("dial", [(0, .0030), (.0275, .0030)], "display-black-glass", segments=32), -.165, 0)
    put(lathe("key-plate", [(0, .0030), (.0150, .0030), (.0175, .0015), (.0175, 0)], STEEL, segments=24), .165, 0); put(box("key", (-.0012, -.0095, .002), (.0012, .0095, .026), STEEL, bevel=.0005), .165, 0); put(oval("key-head", [(0, 0, z) for z in (.018, .022, .034, .038)], [(.012, .004), (.022, .0065), (.022, .0065), (.012, .004)], Y, 14, 2.4, BLACK), .165, 0)
    put(box("slot", (-.0045, -.040, -.001), (.0045, .040, .0022), "backing-black", bevel=.0004), .215, 0); put(pipe("throttle", [(0, .015, -.002), (0, .017, .030)], .0032, STEEL, 8), .215, 0); put(oval("grip", [(0, .017, z) for z in (.026, .030, .044, .050)], [(.012, .008), (.018, .012), (.020, .013), (.010, .007)], X, 14, 2.4, SATIN), .215, 0)
    put(lathe("knob", [(0, .020), (.012, .0195), (.0150, .017), (.0155, .006), (.0085, .004), (.0085, 0)], SATIN, segments=22), .105, .012)
    for x in (-.115, -.095): put(lathe("tell", [(0, .0026), (.0032, .0022), (.0040, 0)], "plastic-red-gloss" if x > -.1 else "lens-acrylic-white", segments=12), x, .025)
    axis = Vector((0, .5, math.sqrt(.75))); hub = Vector((0, .030, .930)); boot = [hub - axis * q for q in (.250, .150, .118, .100, .080, .030)]; P.append(pipe("column", boot, [.040, .040, .034, .028, .024, .022], BLACK, 20)); fuse("mower-dash", P)
    S = []; u = X; v = axis.cross(u); ring = [hub + (u * math.cos(a) + v * math.sin(a)) * .165 for a in (TAU * i / 40 for i in range(40))]; S.append(pipe("rim", ring, .0130, SATIN, 12, "dynamic", closed=True)); q = axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    S.append(shift(lathe("hub", [(0, .012), (.026, .0110), (.036, .004), (.038, -.008), (.030, -.032), (0, -.032)], SATIN, segments=28, role="dynamic"), hub - axis * .006, q))
    for a in (math.radians(20), math.radians(160), math.radians(270)): d = u * math.cos(a) + v * math.sin(a); s = d.cross(axis); S.append(oval("spoke", [hub - axis * .014 + d * .025, hub - axis * .012 + d * .06, hub - axis * .006 + d * .11, hub + d * .162], [(.044, .013), (.034, .012), (.029, .011), (.034, .013)], s, 14, 2.6, SATIN))
    o = fuse("mower-steering-wheel", S); o["role"] = "dynamic"; hang(o, hub)


def body():
    """Foot boards and fenders in one pressed sheet, wheel wells, a tunnel between them, and the frame."""
    line = [(-.200, .345), (-.190, .325), (-.170, .312), (-.140, .308), (.080, .308), (.110, .311), (.134, .322), (.152, .342), (.188, .560), (.198, .592), (.216, .612), (.244, .621), (.300, .622), (.400, .622), (.500, .622), (.600, .621), (.650, .614), (.705, .592), (.755, .552), (.795, .495), (.820, .430), (.830, .370)]; tail = spline([(0, *q) for q in line[14:]], 2); line = line[:14] + [(p.y, p.z) for p in tail]; rows = []; w0 = .500
    for k, (y, z) in enumerate(line):
        a, b = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]; d = Vector((0, b[0] - a[0], b[1] - a[1])).normalized(); n = Vector((0, -d.z, d.y)); w = w0 + (.012 if k > 9 else 0); half = [(0, 0), (.12, 0), (.22, 0), (.245, 0), (.33, 0), (.36, 0), (.45, 0), (w - .024, -.0005), (w - .010, -.0045), (w - .002, -.013), (w, -.024), (w, -.042)]
        full = [(-x, h) for x, h in half[::-1]] + half[1:]; rows.append([Vector((x, y, z)) + n * h for x, h in full])
    sheet = loft("sheet", rows, GREEN, angle=40, thick=.0028, out=lambda c: Vector((0, -.05, 1))); c = lathe("cutter", [(0, -.2), (.0445, -.2), (.0445, .2), (0, .2)], None, segments=36); shift(c, (-.405, .400, .622)); q = sheet.modifiers.new("c", "BOOLEAN"); q.operation = "DIFFERENCE"; q.solver = "EXACT"; q.object = c; apply(sheet); bpy.data.objects.remove(c)
    for i in reversed([i for i, m in enumerate(sheet.data.materials) if m is None]): sheet.data.materials.pop(index=i)
    smooth(sheet, 40); world_uv(sheet); P = [sheet]
    cup = lathe("cup", [(0, .553), (.0350, .553), (.0375, .5555), (.0385, .619), (.0400, .6255), (.0430, .6285), (.0480, .6275), (.0505, .6235), (.0505, .6205), (.0430, .6200), (.0420, .552), (.038, .5495), (0, .5495)], SATIN, segments=36); shift(cup, (-.405, .400, 0)); smooth(cup, 45); P.append(cup)
    for e in (-1, 1):                                           # ribbed rubber mats on the foot boards
        P.append(prism("mat", [(-.165, .3115), (-.140, .3085), (.080, .3085), (.106, .3110), (.106, .3150), (.080, .3125), (-.140, .3125), (-.165, .3155)], *sorted((e * .262, e * .478)), "x", RUB, .0012, 1))
        for k in range(11): y = -.128 + k * .0195; P.append(box("rib", (e * .272, y - .0035, .3120), (e * .468, y + .0035, .3150), RUB, bevel=0))
        x = e * .232; V = [(x, .150, .345), (x, .188, .56), (x, .216, .610), (x, .60, .618), (x, .70, .592), (x, .79, .495), (x, .825, .372), (x, .60, .30), (x, .20, .30)]; q = mesh_from("well", V, [tuple(range(9))], BLACK); q.data.flip_normals() if q.data.polygons[0].normal.x * e < 0 else None; P.append(q); q = mesh_from("well-in", [(v[0] - e * .003, *v[1:]) for v in V], [tuple(range(9))], BLACK); q.data.flip_normals() if q.data.polygons[0].normal.x * e > 0 else None; P.append(q)
    P.append(prism("tunnel", [(-.075, .300), (-.075, .560), (-.050, .600), (.02, .470), (.06, .425), (.15, .410), (.200, .450), (.225, .600), (.40, .640), (.56, .640), (.600, .615), (.600, .300)], -.128, .128, "x", BLACK, .014, 2))
    P.append(prism("tail", [(.792, .300), (.812, .300), (.8245, .3675), (.806, .3675)], -.330, .330, "x", BLACK, .004, 2)); P.append(prism("tail-plate", [(.60, .285), (.60, .300), (.858, .300), (.858, .285)], -.075, .075, "x", GRAY, .003, 2)); P.append(shift(lathe("hitch", [(.0110, .0008), (.0190, .0008), (.0195, 0)], STEEL, segments=20), (0, .832, .300))); P.append(shift(lathe("hole", [(0, .0006), (.0112, .0006)], "backing-black", segments=20), (0, .832, .300)))
    for e in (-1, 1): P.append(shift(prism("reflector", [(-.036, -.014), (.036, -.014), (.036, .014), (-.036, .014)], 0, .006, "z", "plastic-red-gloss", .003, 2), (e * .270, .8165, .425), Matrix.Rotation(math.radians(-78), 4, "X")))
    slot = [box("slot-rim", (-.272, .195 + .06, .6212), (-.314, .335 + .06, .6262), SATIN, bevel=.002), box("slot", (-.286, .205 + .06, .6240), (-.300, .325 + .06, .6266), "backing-black", bevel=0)]; P += slot
    for k in range(5): P.append(box("notch", (-.300, .218 + .06 + k * .024, .6262), (-.308, .224 + .06 + k * .024, .6272), SILVER, bevel=0))
    for e in (-1, 1): P.append(prism("rail", [(-.80, .255), (-.80, .335), (.66, .335), (.66, .255)], *sorted((e * .142, e * .160)), "x", GRAY, .003, 1))
    P += [pipe("axle", [(-.262, REAR, .25), (-.10, REAR, .25), (.10, REAR, .25), (.262, REAR, .25)], .021, GRAY, 14), oval("transaxle", [(-.125, REAR, .262), (-.110, REAR, .262), (-.05, REAR, .262), (.05, REAR, .262), (.110, REAR, .262), (.125, REAR, .262)], [(.09, .09), (.16, .14), (.20, .17), (.20, .17), (.16, .14), (.09, .09)], Y, 20, 3, GRAY)]
    P += [prism("beam", [(.196, -.258), (.236, -.258), (.272, -.07), (.272, .07), (.236, .258), (.196, .258), (.218, .07), (.218, -.07)], FRONT - .024, FRONT + .024, "y", GRAY, .004, 2)]
    P += [pipe("king", [(e * .262, FRONT, .158), (e * .262, FRONT, .262)], .0190, GRAY, 16) for e in (-1, 1)] + [bolt((e * .262, FRONT, .262), (0, 0, 1), .0095, "steel-galvanized") for e in (-1, 1)] + [bolt((0, FRONT - .024, .245), (0, -1, 0), .0110, "steel-galvanized")]
    P += [box("engine", (-.135, -.74, .25), (.135, -.25, .345), "backing-black", bevel=0), pipe("muffler", [(-.17, -.60, .300), (-.262, -.60, .296), (-.285, -.62, .290)], .0145, STEEL, 12)]; fuse("mower-body", P)


def pad(name, L, w, t, side, groove, seed=1, crown=.010):
    """An upholstered pad along +y, underside at z = 0: rounded ends, raised bolsters at both sides, sewn channels across."""
    n, m = 30, 30; rows = []
    for j in range(n + 1):
        q = j / n; q = .5 - .5 * math.cos(math.pi * q); y = q * L; e = min(q, 1 - q) * L; r = .055; fall = 1 if e > r else math.sqrt(max(0, 1 - (1 - e / r) ** 2)); W = w(q) * (.80 + .20 * fall); T = t * (.30 + .70 * fall); ring = []
        g = 0
        for c in groove: g = max(g, math.exp(-((y - c) / .0055) ** 2))
        for i in range(m):
            a = TAU * i / m; c, s = math.cos(a), math.sin(a); x = W / 2 * math.copysign(abs(c) ** .50, c); z = t * .42 + (T * .58 if s > 0 else T * .42) * math.copysign(abs(s) ** .55, s); inner = max(0.0, 1 - (abs(x) / (W * .33)) ** 6)
            if s > 0: z += side * fall * max(0, abs(x) / (W / 2) - .58) * 1.9 * (1 - max(0, abs(x) / (W / 2) - .88) * 7) - .0065 * g * inner * fall - .006 * math.exp(-((abs(x) - W * .325) / .005) ** 2) * fall + crown * inner * fall
            ring.append(Vector((x, y, z)))
        rows.append(ring)
    return loft(name, rows, VINYL, closed=True, caps=True, angle=60, role="dynamic")


def seat():
    """High-backed seat on a black pan with springs and slides."""
    P = []; a = pad("cushion", .42, lambda q: .455 + .015 * math.sin(math.pi * q), .092, .050, (.12, .19, .26, .33)); shift(a, (0, .150, .652), Matrix.Rotation(math.radians(-1), 4, "X")); P.append(a)       # the front edge is at y .15
    b = pad("back", .42, lambda q: .455 - .085 * q ** 2.2, .080, .050, (.09, .16, .23, .30)); shift(b, (0, .555, .690), Matrix.Rotation(math.radians(78), 4, "X")); P.append(b)
    shell = pad("shell", .40, lambda q: .440 - .085 * q ** 2.2, .024, 0, ()); shift(shell, (0, .5565, .690), Matrix.Rotation(math.radians(78), 4, "X") @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Translation((0, .006, -.001))); shell.data.materials.clear(); shell.data.materials.append(material(SATIN)); P.append(shell)
    P.append(prism("pan", [(.185, .644), (.185, .660), (.575, .668), (.612, .720), (.622, .716), (.585, .652)], -.200, .200, "x", SATIN, .004, 2))
    for e in (-1, 1): P.append(box("slide", (e * .150 - .016, .22, .6385), (e * .150 + .016, .52, .6465), STEEL, bevel=.0015, role="dynamic"))
    P.append(pipe("adjust", round_corners([(-.150, .20, .646), (-.150, .150, .640), (-.225, .145, .640)], .02, 4), .0050, STEEL, 10, "dynamic")); o = fuse("mower-seat", P); o["role"] = "dynamic"; hang(o, (0, .40, .645))


def deck():
    """Stamped cutting deck with two spindles, pulley covers, a chute to the right, and small gauge wheels."""
    def edge(x):                                                # front line: two overlapping circles, softened between them
        d = abs(abs(x) - .245); y = -.085 - math.sqrt(max(0.0, .268 ** 2 - d ** 2)); return min(y, -.232 - .02 * math.cos(x / .245 * math.pi / 2)) if abs(x) < .245 else y
    N = 44; front = [(x, edge(x)) for x in (-.505 + 1.010 * i / N for i in range(N + 1))]; out = front + [(.511, -.02), (.511, .10), (.490, .142), (.45, .150), (0, .150), (-.45, .150), (-.490, .142), (-.511, .10), (-.511, -.02)]; m = len(out); c = [Vector((x, y, 0)) for x, y in out]; nrm = []
    for i in range(m): d = (c[(i + 1) % m] - c[i - 1]).normalized(); nrm.append(Vector((d.y, -d.x, 0)))
    rings = [(.010, .0790), (.010, .0730), (.0, .0730), (.0, .150), (-.004, .170), (-.014, .186), (-.030, .1935), (-.050, .1950), (-.062, .2010), (-.075, .2030)]; rows = [[p + n * o + Z * z for p, n in zip(c, nrm)] for o, z in rings]; P = [loft("shell", rows, GRAY, closed=True, angle=50, out=lambda q: Vector((q.x, q.y + .1, .3)))]
    top_ = rows[-1]; P.append(mesh_from("top", top_, [tuple(range(m))], GRAY)); q = P[-1].data; q.flip_normals() if q.polygons[0].normal.z < 0 else None; inside = [p - n * .003 + Z * z for z in (.0735, .19) for p, n in zip(c, nrm)]; P.append(mesh_from("inside", inside, [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)] + [tuple(m + i for i in range(m))[::-1]], GRAY))
    for x in (-.245, .245):
        o = lathe("cover", [(0, .048), (.030, .0475), (.040, .042), (.088, .040), (.100, .034), (.104, .022), (.104, 0)], SATIN, segments=36); smooth(o, 40); shift(o, (x, -.085, .203)); P.append(o)
        for k in range(3): a = k * TAU / 3 + .5; P.append(bolt((x + math.cos(a) * .066, -.085 + math.sin(a) * .066, .2435), (0, 0, 1), .0070, "steel-galvanized"))
        P.append(shift(lathe("fitting", [(0, .012), (.0035, .011), (.0045, .006), (.0065, .005), (.0065, 0)], STEEL, segments=10), (x, -.085, .250))); P += [box("blade", (x - .262, -.085 - .026, .088), (x + .262, -.085 + .026, .092), STEEL, bevel=.001), pipe("spindle", [(x, -.085, .090), (x, -.085, .20)], .017, GRAY, 10)]
    P.append(box("belt-guard", (-.155, -.125, .2025), (.155, -.045, .2260), SATIN, bevel=.006))
    P.append(prism("chute", [(z, -x) for x, z in [(.480, .2065), (.5300, .2010), (.5420, .1890), (.5500, .1000), (.5440, .1000), (.5360, .1860), (.5270, .1950), (.480, .2005)]], -.235, .040, "y", BLACK, .0015, 1))
    for y0, y1 in ((-.2352, -.2322), (.0372, .0402)): P.append(prism("chute-side", [(z, -x) for x, z in [(.500, .2030), (.5285, .1995), (.5405, .1885), (.5478, .1010), (.508, .1010)]], y0, y1, "y", BLACK, 0, 1))
    P += [pipe("chute-hinge", [(-.486, -.225, .2085), (-.486, .030, .2085)], .0050, STEEL, 10)]
    for x, y in ((-.36, -.375), (.36, -.375), (-.44, .185), (.44, .185)):      # gauge wheels on brackets
        o = lathe("gauge", [(.008, .017), (.030, .0165), (.041, .017), (.0465, .0135), (.048, .006), (.048, -.006), (.0465, -.0135), (.041, -.017), (.030, -.0165), (.008, -.017)], BLACK, segments=26); smooth(o, 40); shift(o, (x, y, .068), Matrix.Rotation(math.pi / 2, 4, "Y")); P += [o, pipe("pin", [(x - .024, y, .068), (x + .024, y, .068)], .006, STEEL, 10)]; s = -1 if y < 0 else 1
        P += [box("bracket", (x + e * .0205, min(y - .012, y - s * .075), .056), (x + e * .0235, max(y + .012, y - s * .075), .130), GRAY, bevel=.001) for e in (-1, 1)]
    for x, y in ((-.115, -.17), (.115, -.17), (-.115, .10), (.115, .10)): P += [box("hanger", (x - .003, y - .012, .195), (x + .003, y + .012, .262), GRAY, bevel=.001), bolt((x + math.copysign(.003, x), y, .240), (math.copysign(1, x), 0, 0), .0070, "steel-galvanized")]
    o = fuse("mower-deck", P); o["role"] = "dynamic"


def controls():
    y = .350 + .06; piv = Vector((-.293, .285, .480)); P = [prism("lever", [(p.y, p.z) for p in (Vector((0, .278, .480)), Vector((0, .292, .480)), Vector((0, .305, .700)), Vector((0, .293, .700)))], -.2955, -.2905, "x", STEEL, .0010, 1), oval("grip", [(-.293, .2975 + (z - .685) * .055, z) for z in (.672, .676, .690, .720, .750, .764, .770)], [(.016, .012), (.022, .017), (.026, .021), (.027, .022), (.027, .022), (.021, .017), (.008, .007)], X, 16, 2.4, SATIN)]
    o = fuse("mower-lift-lever", P); o["role"] = "dynamic"; hang(o, piv)
    def foot(name, x, y, z, w, d, piv, tilt):
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(tilt), 4, "X"); Q = [shift(box("plate", (-w / 2, -d / 2, -.0035), (w / 2, d / 2, 0), GRAY, bevel=.0015, role="dynamic"), M=M), shift(box("pad", (-w / 2 + .002, -d / 2 + .002, -.0003), (w / 2 - .002, d / 2 - .002, .0065), RUB, bevel=.002, role="dynamic"), M=M)] + [shift(box("rib", (-w / 2 + .008, q - .0025, .005), (w / 2 - .008, q + .0025, .0088), RUB, bevel=.0009, role="dynamic"), M=M) for q in (-d / 2 + .012 + k * .0125 for k in range(int((d - .020) / .0125) + 1))]
        p = Vector(piv); a = M @ Vector((0, 0, -.004)); s = -math.copysign(1, x); Q.append(pipe("arm", round_corners([a, a + Vector((0, -.012, -.020)), Vector((x, p.y, p.z)), p], .012, 3), .0065, GRAY, 10, "dynamic")); o = fuse(name, Q); o["role"] = "dynamic"; hang(o, piv)
    foot("mower-pedal-drive", -.335, -.120, .372, .070, .150, (-.250, -.110, .340), 12); foot("mower-pedal-brake", .345, -.150, .392, .095, .070, (.250, -.180, .335), 34)


def build():
    hood(); dash(); body(); seat(); deck(); controls()
    for e, n in ((1, "left"), (-1, "right")):
        wheel(f"mower-wheel-rear-{n}", (e * .372, REAR, .25), .25, .200, .108, e, 24, 6)
        kp = Vector((e * .262, FRONT, .19)); K = [pipe("spindle", [kp + Z * -.034, kp + Z * -.050], .021, GRAY, 16, "dynamic"), oval("knuckle", [kp + Vector((e * q, 0, -.046 + q * .5)) for q in (0, .012, .030, .046)], [(.040, .014), (.044, .024), (.040, .030), (.034, .028)], Y, 16, 2.6, GRAY), pipe("stub", [kp + Vector((e * .020, 0, 0)), kp + Vector((e * .100, 0, 0))], .0110, STEEL, 12, "dynamic"), box("steer-arm", tuple(kp + Vector((-.010, .010, -.052))), tuple(kp + Vector((.010, .085, -.044))), GRAY, bevel=.002, role="dynamic")]
        o = fuse(f"mower-knuckle-{n}", K); o["role"] = "dynamic"; hang(o, kp); wheel(f"mower-wheel-front-{n}", (e * .368, FRONT, .19), .19, .150, .078, e, 20, 5, parent=o)
    for q in bpy.data.objects:                                  # the origin is the middle of the length, on the center line
        if q.parent is None: q.location.y += .03
