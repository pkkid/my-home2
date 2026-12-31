"""Massage chair: one big curved shell at the back that ends in a hood, two swept arms with deep wells, and loose black
leatherette over the padding. Everything soft is a surface laid along a side-view line and pushed out by a height function,
so seams, channels, and folds are real shape and not paint. x is across, the front is -y."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector, noise
from bl.common import *

LEATHER, SHELL, SILVER, DARK, GLOSS = "leather-black", "plastic-charcoal-shell", "plastic-silver-gray", "plastic-black-satin", "screen-black-gloss"
GRAIN = .18                                                          # size of the leather texture in meters


# ---------------------------------------------------------------- tools

class Line:
    """A smooth line in side view through (y, z) points, measured by length."""
    def __init__(s, pts, n=24):
        s.p = []; P = [Vector(p) for p in pts]
        for k in range(len(P) - 1):
            a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
            for i in range(n): t = i / n; s.p.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        s.p.append(P[-1]); s.at_len = [0]
        for a, b in zip(s.p, s.p[1:]): s.at_len.append(s.at_len[-1] + (b - a).length)
        s.length = s.at_len[-1]
    def at(s, t):
        q = max(0, min(1, t)) * s.length; k = max(0, min(len(s.p) - 2, next((i for i, l in enumerate(s.at_len) if l > q), len(s.p) - 1) - 1)); f = (q - s.at_len[k]) / max(1e-9, s.at_len[k + 1] - s.at_len[k]); return s.p[k].lerp(s.p[k + 1], f)
    def normal(s, t):
        d = (s.at(min(1, t + .02)) - s.at(max(0, t - .02))).normalized(); return Vector((-d.y, d.x))


def table(pts):
    """A smooth function through (input, value) pairs, without overshoot."""
    pts = sorted(pts); xs, ys = zip(*pts); d = [(b - a) / (q - p) for a, b, p, q in zip(ys, ys[1:], xs, xs[1:])]; m = [d[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]
    def f(x):
        x = max(xs[0], min(xs[-1], x)); k = next((i for i in range(len(xs) - 1) if x <= xs[i + 1]), len(xs) - 2); h = xs[k + 1] - xs[k]; t = (x - xs[k]) / h
        return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[k] + (t ** 3 - 2 * t * t + t) * h * m[k] + (3 * t * t - 2 * t ** 3) * ys[k + 1] + (t ** 3 - t * t) * h * m[k + 1]
    return f


def step(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def spread(n, tight=0.0): return [t - tight * math.sin(2 * math.pi * t) / (2 * math.pi) for t in (i / n for i in range(n + 1))]     # 0 to 1, closer together at both ends


def surface(name, points, mats, pick=None, closed=False, flip=False, angle=60, uv_scale=GRAIN):
    """A skin over rows of points. pick(row, column) chooses the material. Texture follows the real length along both directions."""
    bm = bmesh.new(); layer = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(p) for p in row] for row in points]; nr, nc = len(V), len(V[0]); mid = nc // 2
    along = [0.0]
    for r in range(1, nr): along.append(along[-1] + sum((V[r][c].co - V[r - 1][c].co).length for c in (nc // 4, mid, 3 * nc // 4)) / 3)
    U = []
    for row in V:
        u = [0.0]
        for a, b in zip(row, row[1:] + row[:1]): u.append(u[-1] + (b.co - a.co).length)
        U.append([q - u[mid] for q in u])
    for r in range(nr - 1):
        for c in range(nc if closed else nc - 1):
            e = (c + 1) % nc; vs = [V[r][c], V[r][e], V[r + 1][e], V[r + 1][c]]; uv = [(U[r][c], along[r]), (U[r][c + 1], along[r]), (U[r + 1][c + 1], along[r + 1]), (U[r + 1][c], along[r + 1])]
            keep = [i for i in range(4) if (vs[i].co - vs[i - 1].co).length > 1e-6]
            if len(keep) < 3: continue
            f = bm.faces.new([vs[i] for i in keep]); f.material_index = pick(r, c) if pick else 0
            for l, i in zip(f.loops, keep): l[layer].uv = (uv[i][0] / uv_scale, uv[i][1] / uv_scale)
    if flip: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mats); smooth(o, angle); return o


def pad(name, size, place, mat=LEATHER, soft=.55, outline=.45, n=(24, 10)):
    """A stuffed pad: a flattened ball with a squarish outline. size is width, height, thickness; it lies in x and z and faces -y."""
    w, h, t = (q / 2 for q in size); p = lambda v, e: math.copysign(abs(v) ** e, v); rows = []
    line = -math.acos(.80 ** (1 / soft)); turns = sorted([math.pi * (j / n[1] - .5) for j in range(n[1] + 1)] + ([line - .030, line, line + .030] if mat == LEATHER else []))
    for b in turns:
        row = []; stitch = .0024 if mat == LEATHER and abs(b - line) < 1e-9 else 0
        for i in range(n[0]):
            a = 2 * math.pi * i / n[0]; r = p(math.cos(b), soft); q = Vector((w * r * p(math.cos(a), outline), t * p(math.sin(b), soft + .25), h * r * p(math.sin(a), outline)))
            if mat == LEATHER: q.y += stitch + (.0030 * noise.noise(Vector((q.x * 22, q.z * 13, w * 99))) + .0022 * folds(q.x, q.z, w * 77 + h * 31, 30, 9)) * (1 if b < 0 else 0) * r
            row.append(q)
        rows.append(row)
    o = surface(name, rows, mat, closed=True, angle=80); o.data.transform(place); world_uv(o); return o


def place(x, y, z, lean=0, turn=0, roll=0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-lean), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")


# ---------------------------------------------------------------- the back shell

TOP = 1.19
FRONT = table([(.10, .270), (.25, .200), (.40, .125), (.50, .080), (.60, .055), (.70, .050), (.80, .072), (.90, .125), (1.0, .205), (1.08, .285), (1.14, .355), (1.17, .395), (TOP, .425)])
BACK = table([(.10, .440), (.20, .510), (.30, .575), (.40, .632), (.50, .680), (.60, .716), (.70, .736), (.80, .740), (.90, .722), (1.0, .678), (1.08, .620), (1.14, .550), (1.17, .497), (1.183, .462), (TOP, .425)])
WIDE = table([(.10, .325), (.30, .348), (.50, .366), (.60, .371), (.70, .370), (.80, .363), (.90, .350), (1.0, .327), (1.06, .306), (1.11, .278), (1.145, .244), (1.168, .202), (1.181, .150), (1.1875, .085), (TOP, .0)])


def hood_point(theta, z, inset=0.0):
    k = 2 / 2.7; s, c = math.sin(theta), max(0, math.cos(theta)); z2 = z - inset * step(.95, TOP, z) * 1.0; x, f, b = max(0, WIDE(z) - inset), FRONT(z), BACK(z) - inset
    return Vector((math.copysign(abs(s) ** k * x, s), f + max(0, b - f) * c ** k, z2))


def hood():
    nt, up = 44, 34; thetas = [math.pi * (q - .5) for q in spread(nt, .35)]; side = lambda th: abs(math.sin(th))
    sweep = lambda th: .565 + .245 * side(th) ** 3.6; band = lambda th: .017 + .058 * side(th) ** 7          # the silver sweep: high and wide at the front, low and thin behind
    rows = []
    for i in range(up + 1):
        t = i / up; t = 1 - (1 - t) ** 1.7; rows.append(lambda th, t=t: sweep(th) + (TOP - sweep(th)) * t)
    rows = [lambda th, t=t: (.085 + (sweep(th) - band(th) - .085) * t) for t in (0, .02, .2, .4, .6, .8, .97)] + [lambda th: sweep(th) - band(th), lambda th: sweep(th) - .003] + rows
    dip = {7: .004, 8: .004}                                             # the band sits in a shallow groove
    pts = [[hood_point(th, f(th), dip.get(r, 0)) for th in thetas] for r, f in enumerate(rows)]
    outer = surface("hood", pts, [SHELL, SILVER, DARK], lambda r, c: 1 if r == 7 else 2 if r in (6, 8) else 0, angle=50)
    # the rounded lip around the opening, silver on its outer half, and the dark lining inside
    edge = [f(math.pi / 2) for f in rows[9:]]; lip = []
    n = len(edge); path = [(s, z) for s, z in [(1, z) for z in edge] + [(-1, z) for z in edge[-2::-1]]]
    for s, z in path:
        base = hood_point(s * math.pi / 2, z); inner = hood_point(s * math.pi / 2, z, .034); d = inner - base; d = d.normalized() * .034 if d.length > 1e-4 else Vector((0, 0, -.034)); fwd = Vector((0, -1, 0))
        lip.append([base + d * a + fwd * b for a, b in ((0, 0), (.06, .0062), (.16, .0100), (.30, .0115), (.33, .0095), (.36, .0115), (.60, .0125), (.85, .0095), (1, .0010))] + [hood_point(s * math.pi / 2, z, i) + Vector((0, y, 0)) for i, y in ((.035, .001), (.040, .030))])
    rim = surface("rim", lip, [SILVER, SHELL], lambda r, c: 0 if c < 3 else 1, flip=True, angle=50)
    zs = [.50 + (TOP - .50) * (1 - (1 - i / 22) ** 1.6) for i in range(23)]; ths = [math.pi * (q - .5) for q in spread(30, .3)]
    lining = surface("lining", [[hood_point(th, z, .036) + Vector((0, .006, 0)) for th in ths] for z in zs], LEATHER, flip=True, angle=80)
    return [outer, rim, lining]


# ---------------------------------------------------------------- arms

def arm(s):
    """Sections stand along the top edge of the arm and reach down to the base. In front the top is closed, behind it opens into the well."""
    top = Line([(.175, .835), (.080, .842), (-.060, .818), (-.200, .764), (-.320, .690), (-.408, .588), (-.454, .455), (-.467, .310), (-.458, .170), (-.434, .072)]); foot = Line([(.260, .085), (.10, .075), (-.15, .070), (-.37, .070)]); rows, info = [], []
    for q in sorted([i / 40 for i in range(41)] + [.338, .342, .3455, .3495, .354, .362]):
        t = q; T, B = top.at(t), foot.at(t); T = Vector((0, *T)); B = Vector((0, *B)); down = (B - T); L = down.length; down.normalize(); N = top.normal(t); n = Vector((0, -N.x, -N.y)); n = -n if n.z < 0 and t < .5 else n
        well = 1 - step(.3375, .3540, t); depth = .215 * well; XO = .3795 - .024 * (1 - step(0, .18, t)) - .012 * step(.55, 1, t); xa, xb, xi = XO - .034 - .026 * well, .287 + .006 * step(.4, 1, t) + .026 * step(.35, .8, t), .247 + .030 * step(.35, .8, t); low = .085 * well
        full = min(1, L / .12); e = min(1, depth / .02); r = .011
        sec = [(XO - .020, L), (XO - .004, L * .62), (XO, L * .30), (XO, .034 * full), (XO - .0012, .012 * full), (XO - .0050, .0036 * full), (XO - .0110, 0),
               (xa + .006, 0), (xa + .0008, .002 * e + .003 * well), (xa - .0015, .012 * e), (xa - .004, depth * .6), (xa - .012, depth), (xb + .012, depth), (xb + .003, low + depth * .5), (xb, low + .016 * e), (xb - .006, low + .004 * e), (xb - .018, low),
               (xi + .014, low), (xi + .005, low + .004), (xi + .001, low + .013 * full), (xi, low + .034 * full), (xi, L * .5), (xi + .010, L)]
        rows.append([Vector((s * x, 0, 0)) + T + down * min(q, L) for x, q in sec]); info.append((t, T.z, well))
    def pick(r, c):
        t, z, well = info[r]
        if c >= 9 and t < .3375: return 2
        if 6 <= c <= 19 and t >= .3375: return 1 if t < .60 else 0
        if c in (6, 7, 8): return 1
        if c in (4, 5): return 1 if t < .94 else 0
        return 0
    parts = [surface("arm", rows, [SHELL, SILVER, LEATHER], pick, flip=s < 0, angle=38)]
    # seam between the silver cap and the black front: a thin dark strip in the joint
    parts.append(pad("forearm-pad", (.180, .210, .058), place(s * .266, -.070, .690, 0, 90 + s * 4, s * -16), n=(24, 8), soft=.5, outline=.55))
    return parts


# ---------------------------------------------------------------- padding

def folds(x, v, seed, fx=26, fv=3.2):
    """Soft creases that run mostly along v, never two alike."""
    a = noise.noise(Vector((x * fx + 1.2 * noise.noise(Vector((x * 6, v * 2.4, seed))), v * fv, seed))); b = noise.noise(Vector((x * fx * 2.3, v * fv * 1.7, seed + 9))); return (1 - abs(a) * 2.2) ** 3 * .7 + b * .35


def back_pad():
    line = Line([(-.030, .372), (.045, .392), (.105, .470), (.165, .600), (.228, .740), (.292, .880), (.345, .990), (.390, 1.075)]); rows = []; half = table([(0, .200), (.12, .222), (.45, .216), (.8, .200), (1, .180)])
    us = [2 * q - 1 for q in spread(42, .45)]
    for v in spread(44, .15):
        p, n, w = line.at(v), line.normal(v), half(v); row = []
        for u in us:
            x = u * w; edge = abs(u) ** 5; loose = step(.04, .16, v) * (1 - step(.52, .74, v))
            h = .018 + .010 * math.cos(u * math.pi / 2) - .068 * edge + .014 * math.exp(-((abs(x) - .085) / .040) ** 2) * step(.1, .3, v)      # two soft tracks beside the spine
            h += loose * (1 - edge) * (.0110 * folds(x - .16 * (v - .3) * x / .2, v, 4) + .006 * folds(x, v, 7, 52, 5)) + .0022 * folds(x, v, 12, 18, 14) * (1 - edge)
            h -= .0045 * math.exp(-((abs(x) - .150 + .025 * v) / .0045) ** 2) * step(.05, .2, v)                                             # stitched seams
            row.append(Vector((x, p.x + n.x * h, p.y + n.y * h)))
        rows.append(row)
    liner = []                                                        # padded sides that close the space between the back and the shell
    for v in spread(12):
        p, n = line.at(v), line.normal(max(.12, v)); w = WIDE(min(p.y, 1.15)) - .040
        liner.append([Vector((w * u, p.x + n.x * h, p.y + n.y * h)) for u in [i / 12 - 1 for i in range(25)] for h in (-.040 + .052 * abs(u) ** 6 + .020 * math.exp(-((abs(u) - .80) / .10) ** 2),)])
    return [surface("back-pad", rows, LEATHER, angle=80), surface("back-liner", liner, LEATHER, angle=80)]


def seat_pad():
    line = Line([(.105, .345), (.045, .392), (-.040, .402), (-.140, .418), (-.240, .431), (-.305, .430), (-.342, .412), (-.356, .380), (-.350, .345), (-.330, .325)]); rows = []; us = [2 * q - 1 for q in spread(44, .5)]
    for v in spread(40, .1):
        p, n = line.at(v), -line.normal(v); w = .238 + .010 * step(.3, .8, v); row = []; seam = .0060 * math.exp(-((v - .800) / .012) ** 2)
        for u in us:
            x = u * w; edge = abs(u) ** 6; corner = step(.45, .95, abs(u)) * step(.12, .45, v) * (1 - step(.62, .78, v))
            h = .012 * (1 - u * u) * step(.0, .4, v) - .052 * edge - seam - .010 * math.exp(-(u / .30) ** 2) * math.exp(-((v - .28) / .2) ** 2)
            fan = noise.noise(Vector((math.atan2(abs(x) - .10, .46 - v) * 5.5 + 11 * (u > 0), 1.4 * math.hypot(abs(x) - .1, (v - .46) * .5) * 6, 2)))
            h += corner * .0170 * (1 - abs(fan) * 2) ** 3 * .75 + .0036 * folds(v * .3, x * 3, 21, 24, 3) * (1 - edge) * (1 - step(.68, .8, v)) + .0016 * noise.noise(Vector((x * 14, v * 7, 5)))
            row.append(Vector((x, p.x + n.x * h, p.y + n.y * h)))
        rows.append(row)
    return surface("seat-pad", rows, LEATHER, angle=80)


def pillow():
    """Head pillow: gathered along its top seam, smooth and full below, with a flat flap that goes up over the back."""
    lean, W2, H2 = 26, .198, .158; M = place(0, .256, .940, lean); rows = []; us = [2 * q - 1 for q in spread(44, .4)]; out = []
    pleat = [noise.noise(Vector((u * 13, 3.3, 1))) for u in us]
    for v in spread(30, .55):                                             # from the top seam to the bottom edge
        q = 2 * v - 1; row = []
        for u, g in zip(us, pleat):
            wide = W2 * (1 - .06 * q * q - .16 * step(.3, 1, q) * abs(q) ** 3); x = u * wide * (1 - .10 * abs(q) ** 4); z = -q * H2 * (1 - .16 * abs(u) ** 3.5 * (1 if q > 0 else .35)) - .012 * step(0, 1, q) * (1 - u * u)
            body = max(0, 1 - abs(u) ** 3.2) ** .5 * max(0, 1 - abs(q) ** (3.4 if q > 0 else 2.6)) ** .5; h = .070 * body
            near = math.exp(-v * 4.2) * (1 - math.exp(-v * 40)); h += near * .036 * (g if g > 0 else g * .6) * (1 - abs(u) ** 4) + body * (.0032 * folds(x, v * .5, 31, 20, 4) + .0035 * noise.noise(Vector((x * 9, v * 3, 8))))
            row.append(Vector((x, -h, z)))
        rows.append(row)
    p = surface("pillow", rows, LEATHER, angle=80); b = pad("pillow-back", (2 * W2 * .96, 2 * H2 * .95, .034), Matrix.Translation((0, .004, -.004)), n=(28, 8)); pts = []
    for i in range(29):
        t = i / 28; u = 2 * t - 1; k = min(range(len(us)), key=lambda c: abs(us[c] - u)); pts.append(rows[-1][k] + Vector((0, -.001, 0)))
    pipe = tube("piping", [Vector(q) for q in pts[::2]], [.0034] * len(pts[::2]), LEATHER, 6); flap = []
    fl = Line([(-.002, H2 - .010), (-.004, H2 + .025), (.004, H2 + .055), (.022, H2 + .083), (.048, H2 + .098)])
    for v in spread(18, .3):
        q, n = fl.at(v), fl.normal(v); row = []
        for u in [2 * k - 1 for k in spread(30, .5)]:
            x = u * (.134 - .010 * v); h = .020 * max(0, 1 - abs(u) ** 5) ** .5 * (1 - .75 * math.exp(-v * 16)) + .0095 * folds(x, v * .35, 44, 17, 5) * (1 - abs(u) ** 6) * (1 - .4 * v) - .012 * abs(u) ** 8; row.append(Vector((x, q.x + n.x * h, q.y + n.y * h)))
        flap.append(row)
    f = surface("flap", flap, LEATHER, angle=80)
    for o in (p, b, pipe, f): o.data.transform(M)
    return [p, b, pipe, f]


# ---------------------------------------------------------------- calf and foot rest

RIB = [-1, -.99, -.95, -.86, -.70, -.63, -.59, -.55, -.35, 0, .35, .55, .59, .63, .70, .86, .95, .99, 1]


def rests(name, line, half, tall, waist, rise, rows_n=30, side=.10):
    """Two troughs between three padded walls. half: width to each side, tall(v): height of the walls over the trough floor."""
    rows = []
    for v in spread(rows_n, .55):
        p, n = line.at(v), -line.normal(v); a = min(1, v / .13); b = min(1, (1 - v) / .13); e = (max(0, 1 - (1 - a) ** 2.4) * max(0, 1 - (1 - b) ** 2.4)) ** (1 / 2.4); bow = math.sin(math.pi * v); wo, wc = .036 + waist * bow, .040 + waist * .8 * bow; H = tall(v) * (.45 + .55 * e); base = -.030 * (1 - e); cols = []
        def rib(c, w, out):
            for o in RIB:
                k = abs(o); lift = (1 - k ** 4.6) ** (1 / 2.8) if k < 1 else 0; seam = .0032 * math.exp(-((k - .59) / .035) ** 2) * e
                cols.append((c + w * o, base + H * lift - seam if not (out and o * out > .93) else base + H * lift * .92 - (side if o == out else .012 if k > .985 else 0)))
        fill = rise(v); slit = .0012 + .0125 * bow ** 1.5 * (1 - fill)
        def trough(x0, x1):                                           # an air pad lies in each trough; the slits beside it open in the middle and close at the ends
            a, b = x0 + slit, x1 - slit; cols.append((x0 + slit * .3, base + H * .92 * fill))
            for q in (-1, -.97, -.88, -.70, -.40, 0, .40, .70, .88, .97, 1): cols.append(((a + b) / 2 + (b - a) / 2 * q, base + H * (.92 * fill + (1 - fill) * .06) + H * (1 - fill) * .42 * (max(0, 1 - abs(q) ** 4.5)) ** (1 / 2.4)))
            cols.append((x1 - slit * .3, base + H * .92 * fill))
        co = half - wo; rib(-co, wo, -1); trough(-co + wo, -wc); rib(0, wc, 0); trough(wc, co - wo); rib(co, wo, 1)
        rows.append([Vector((x, p.x + n.x * h, p.y + n.y * h)) for x, h in cols])
    return surface(name, rows, LEATHER, flip=False, angle=70)


def face_out(parts):
    """Turns every part so its front sides are the ones a visitor sees: looks at the chair from all around and flips parts seen from behind."""
    from mathutils.bvhtree import BVHTree
    V, F, owner = [], [], []
    for k, o in enumerate(parts): b = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [[b + i for i in p.vertices] for p in o.data.polygons]; owner += [k] * len(o.data.polygons)
    tree = BVHTree.FromPolygons(V, F); score = [0] * len(parts); c = Vector((0, 0, .6))
    for k in range(140):
        z = 1 - 1.15 * (k + .5) / 140; a = k * 2.39996; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); x = d.orthogonal().normalized(); y = d.cross(x)
        for i in range(-20, 21):
            for j in range(-20, 21):
                to = -d; p, n, f, _ = tree.ray_cast(c + d * 3 + (x * i + y * j) * .05, to)
                if p is not None: score[owner[f]] += 1 if n.dot(to) < 0 else -1
    for o, q in zip(parts, score):
        if q < 0: o.data.flip_normals()


def build():
    parts = hood()
    for s in (-1, 1): parts += arm(s)
    parts += [*back_pad(), seat_pad(), *pillow()]
    parts.append(rests("calf", Line([(-.316, .388), (-.368, .352), (-.452, .264), (-.520, .185), (-.545, .150)]), .258, lambda v: .088, .009, lambda v: 1 - step(.02, .24, v) * (1 - .8 * step(.80, .98, v)), 27, .085))
    parts.append(rests("foot", Line([(-.478, .205), (-.512, .160), (-.560, .100), (-.610, .066), (-.662, .058), (-.700, .046), (-.712, .020)]), .262, lambda v: .088 - .042 * step(.45, .95, v), .007, lambda v: .6 * (1 - step(.0, .10, v)) + step(.66, .88, v), 29, .060))
    for s in (-1, 1):
        parts.append(pad("shoulder-pad", (.255, .325, .074), place(s * .266, .158, .938, 0, 90 - s * 9, s * -31), n=(26, 9), soft=.5, outline=.62))
        parts.append(pad("shoulder-shell", (.225, .265, .046), place(s * .302, .166, .922, 0, 90 - s * 6, s * -31), SHELL, n=(24, 7), soft=.42, outline=.66))
        parts.append(pad("waist-pad", (.135, .200, .062), place(s * .196, .085, .585, 24, s * 24), n=(24, 8), soft=.5, outline=.42))
    # behind and under the soft parts
    parts += [box("seat-frame", (-.250, -.320, .085), (.250, .250, .350), DARK, .010), box("back-frame", (-.200, .180, .350), (.200, .420, .560), DARK, .010), box("calf-frame", (-.215, -.500, .130), (.215, -.330, .240), DARK, .020)]
    parts.append(box("plinth", (-.300, -.300, 0), (.300, .560, .070), DARK, .018)); parts.append(box("foot-frame", (-.235, -.640, .012), (.235, -.480, .090), DARK, .020))
    # control pad on the arm to the right as you face the chair
    c = Matrix.Translation((.326, -.300, .7040)) @ Matrix.Rotation(math.radians(37), 4, "X"); K = [pad("control", (.066, .128, .014), Matrix.Rotation(math.radians(-90), 4, "X"), GLOSS, soft=.35, outline=.55, n=(28, 6))]
    ring = lathe("dial", [(.0090, .0040), (.0098, .0072), (.0112, .0080), (.0140, .0080), (.0150, .0070), (.0150, .0040)], SILVER, 28); ring.data.transform(Matrix.Translation((0, .012, 0))); K.append(ring)
    for y in (-.020, -.036): K += [box("button", (x - .0065, y - .0045, .0050), (x + .0065, y + .0045, .0076), DARK, .0012) for x in (-.013, .013)]
    for o in K: o.data.transform(c); parts.append(o)
    for o in parts:
        if not o.data.uv_layers: world_uv(o)
        o.data.uv_layers[0].name = "UVMap"
    face_out(parts); chair = join("massage-chair", parts)
    for v in chair.data.vertices: v.co.z = max(0, v.co.z)
    print("extent", [(round(min(v.co[i] for v in chair.data.vertices), 3), round(max(v.co[i] for v in chair.data.vertices), 3)) for i in range(3)])
