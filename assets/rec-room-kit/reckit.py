"""Furniture and small things of the rec room. Every build.py in assets/rec-room-* calls one function from here."""
import math, random
import bmesh, bpy
from mathutils import Matrix, Vector, noise
from bl.common import *
from shapes import *
import appliance as A
import cushionkit as soft
import lampkit as L
from coldkit import inner, liner, wires
PINE, IRON, CHERRY, DARKWOOD, BRASS, BLACK, STEEL = "wood-pine-knotty-amber", "iron-black-satin", "wood-cherry-red", "wood-cherry-dark", "metal-brass-antique", "plastic-black-satin", "steel-brushed-vertical"


def hang(o, at):
    """The object's own origin at its hinge."""
    at = Vector(at); o.data.transform(Matrix.Translation(-at)); o.location = at; o["role"] = "dynamic"; return o


def shift(o, d): o.data.transform(Matrix.Translation(d)); o.data.update(); return o
def spin(o, deg, axis="Z", at=(0, 0, 0)): o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-Vector(at))); o.data.update(); return o


def panel_front(x0, x1, z0, z1, y, mat, rail=0.05, t=0.02, seed=1, role="shell"):
    """A cabinet door or drawer front seen from -y: four rails and a raised field. y is its front."""
    g = [board("r", (x0, y, z0), (x0 + rail, y + t, z1), mat, "z", 0.003, seed, role), board("r", (x1 - rail, y, z0), (x1, y + t, z1), mat, "z", 0.003, seed + 1, role), board("r", (x0 + rail, y, z0), (x1 - rail, y + t, z0 + rail), mat, "x", 0.003, seed + 2, role), board("r", (x0 + rail, y, z1 - rail), (x1 - rail, y + t, z1), mat, "x", 0.003, seed + 3, role)]
    a, b, c, d = x0 + rail, x1 - rail, z0 + rail, z1 - rail; long = "z" if d - c > b - a else "x"; g.append(board("f", (a, y + 0.010, c), (b, y + t - 0.001, d), mat, long, 0, seed + 4, role))
    s = min(0.022, (b - a) * .2, (d - c) * .2); f = extrude("f", [(a + 0.004, c + 0.004), (b - 0.004, c + 0.004), (b - 0.004, d - 0.004), (a + 0.004, d - 0.004)], 0.0085, mat, "y", y + 0.0025, role=role); k = f.data
    for v in k.vertices:
        if v.co.y < y + 0.005: v.co.x += s if v.co.x < (a + b) / 2 else -s; v.co.z += s if v.co.z < (c + d) / 2 else -s
    k.update(); harden(f, 30); g.append(grain(f, long, seed + 5)); return g


def tee(x, z, y, s=1.0):
    """A black iron drop pull."""
    return [place(turned("p", [(0, 0), (0.014 * s, 0), (0.012 * s, 0.005), (0.005, 0.007), (0.005, 0.016), (0, 0.018)], IRON, 12, role="dynamic"), (x, y, z), (0, -1, 0)), rod("p", bend([(x, y - 0.013, z), (x - 0.016 * s, y - 0.015, z - 0.018 * s), (x - 0.010 * s, y - 0.013, z - 0.040 * s), (x, y - 0.011, z - 0.047 * s), (x + 0.010 * s, y - 0.013, z - 0.040 * s), (x + 0.016 * s, y - 0.015, z - 0.018 * s), (x, y - 0.013, z)], 4), 0.0034 * s, IRON, 6)]


def bar_cabinet():
    """Rustic pine bar: plank top with a steel sink let in on the left, three drawers, three doors with iron straps."""
    W, D, H = 1.06, 0.50, 0.92; x, y0, y1 = W / 2 - 0.025, -D / 2 + 0.030, D / 2 - 0.004; t = 0.036; body = []
    sx0, sx1, sy0, sy1 = -0.475, -0.095, -0.185, 0.175         # the hole for the sink
    for a, b, c, d, s in ((-W / 2, sx0, -D / 2, D / 2, 1), (sx1, W / 2, -D / 2, -0.09, 2), (sx1, W / 2, -0.09, 0.09, 3), (sx1, W / 2, 0.09, D / 2, 4), (sx0, sx1, -D / 2, sy0, 5), (sx0, sx1, sy1, D / 2, 6)): body.append(board("top", (a, c, H - t), (b, d, H), PINE, "x", 0.0015, s))
    for s in (-1, 1): body.append(board("side", (s * x, y0, 0.03), (s * (x - 0.022), y1, H - t), PINE, "z", 0.003, 7 + s))
    body += [board("back", (-x + 0.022, y1 - 0.010, 0.05), (x - 0.022, y1, H - t), PINE, "x", 0, 9), board("floor", (-x + 0.022, y0 + 0.02, 0.070), (x - 0.022, y1 - 0.010, 0.088), PINE, "x", 0.001, 10), board("rail", (-x + 0.022, y0, 0.665), (x - 0.022, y0 + 0.022, 0.690), PINE, "x", 0.002, 11), board("rail", (-x + 0.022, y0, 0.845), (x - 0.022, y0 + 0.022, H - t), PINE, "x", 0.002, 12), board("deck", (-0.07, y0 + 0.022, 0.655), (x - 0.022, y1 - 0.01, 0.667), PINE, "x", 0, 13)]
    body.append(board("plinth", (-x - 0.012, y0 - 0.014, 0), (x + 0.012, y0 + 0.012, 0.075), PINE, "x", 0.006, 14)); body += [board("plinth", (s * (x + 0.012), y0 + 0.012, 0), (s * (x - 0.010), y1, 0.075), PINE, "y", 0.006, 15 + s) for s in (-1, 1)]
    w = (2 * x - 0.044) / 3; xs = [-x + 0.022 + w * i for i in range(4)]; body += [board("post", (q - 0.012, y0, 0.075), (q + 0.012, y0 + 0.022, 0.845), PINE, "z", 0.002, 20 + i) for i, q in enumerate(xs[1:3])]; body.append(board("shelf", (-x + 0.022, y0 + 0.06, 0.355), (x - 0.022, y1 - 0.01, 0.373), PINE, "x", 0.002, 23))
    iron = []
    for i in range(3):
        body += panel_front(xs[i] + 0.016, xs[i + 1] - 0.016, 0.694, 0.841, y0 - 0.014, PINE, 0.026, 0.018, 30 + 7 * i); iron += tee((xs[i] + xs[i + 1]) / 2, 0.775, y0 - 0.0115)
    fuse("cabinet", body)
    for i, side in enumerate((-1, -1, 1)):               # hinged left, left, right like the real ones
        side = (-1, 1, 1)[i]; a, b = xs[i] + 0.015, xs[i + 1] - 0.015; p = panel_front(a, b, 0.094, 0.660, y0 - 0.016, PINE, 0.048, 0.020, 60 + 7 * i, "dynamic"); h = a if side < 0 else b; p += tee(b - 0.024 if side < 0 else a + 0.024, 0.40, y0 - 0.016)
        for z in (0.165, 0.595): p += [box("s", (h, y0 - 0.0185, z - 0.010), (h - side * 0.055, y0 - 0.0155, z + 0.010), IRON, 0.001, role="dynamic"), place(turned("k", [(0, 0), (0.016, 0), (0.014, 0.003), (0, 0.004)], IRON, 10, role="dynamic"), (h - side * 0.058, y0 - 0.0158, z), (0, -1, 0)), rod("pin", [(h, y0 - 0.016, z - 0.018), (h, y0 - 0.016, z + 0.018)], 0.005, IRON, 8)]
        hang(fuse(f"door-{i + 1}", p), (h, y0 - 0.014, 0.37))
    fuse("iron", iron); sink = [A.loft("bowl", [(sx0 - 0.010, sx1 + 0.010, sy0 - 0.010, sy1 + 0.010, 0.03, H + 0.0005), (sx0 - 0.010, sx1 + 0.010, sy0 - 0.010, sy1 + 0.010, 0.03, H + 0.003), (sx0 + 0.004, sx1 - 0.004, sy0 + 0.004, sy1 - 0.060, 0.045, H + 0.0035), (sx0 + 0.010, sx1 - 0.010, sy0 + 0.010, sy1 - 0.066, 0.05, H - 0.004), (sx0 + 0.022, sx1 - 0.022, sy0 + 0.022, sy1 - 0.078, 0.055, H - 0.135), (sx0 + 0.045, sx1 - 0.045, sy0 + 0.045, sy1 - 0.100, 0.05, H - 0.150)], "steel-brushed", plane="xy", k=6, caps=(False, True))]
    cx, cy = (sx0 + sx1) / 2, (sy0 + sy1 - 0.056) / 2; sink.append(shift(turned("drain", [(0.034, 0.0), (0.034, 0.0015), (0.028, 0.002), (0.026, -0.0005), (0, -0.0005)], "metal-chrome-brushed", 24), (cx, cy, H - 0.1498))); fuse("sink", sink)
    fy = sy1 - 0.028; z = H + 0.0035; tap = [A.solid("base", cx - 0.085, cx + 0.085, fy - 0.020, fy + 0.020, z, z + 0.012, IRON, r=0.019, e=0.003, plane="xy")] + [shift(turned("post", [(0.017, 0), (0.017, 0.006), (0.012, 0.014), (0.011, 0.045), (0.014, 0.05), (0, 0.055)], IRON, 18), (cx + q, fy, z + 0.010)) for q in (-0.058, 0, 0.058)]
    neck = [(cx, fy, z + 0.05), (cx, fy, z + 0.20), (cx, fy - 0.015, z + 0.255), (cx, fy - 0.065, z + 0.285), (cx, fy - 0.115, z + 0.255), (cx, fy - 0.125, z + 0.205)]; tap.append(rod("neck", bend(neck, 7), 0.0085, IRON, 12)); tap.append(rod("tip", [neck[-1], (cx, fy - 0.127, z + 0.185)], 0.011, IRON, 12)); fuse("tap", tap)
    for n, q in (("lever-left", -0.058), ("lever-right", 0.058)): s = 1 if q > 0 else -1; hang(fuse(n, [rod("l", bend([(cx + q, fy, z + 0.064), (cx + q + s * 0.03, fy - 0.004, z + 0.072), (cx + q + s * 0.062, fy - 0.008, z + 0.066)], 4), [0.007, 0.0065, 0.006, 0.0055, 0.005, 0.005, 0.005, 0.0055, 0.006], IRON, 8)]), (cx + q, fy, z + 0.06))


def bar_cart():
    """Narrow pine cart with a black tray, one drawer, slatted wine shelves, on casters."""
    W, D, H = 0.36, 0.38, 0.82; w, d = W / 2, D / 2; P = PINE; g = [board("top", (-w, -d, H - 0.022), (w, d, H - 0.002), P, "x", 0.003, 1), A.solid("tray", -w + 0.02, w - 0.02, -d + 0.02, d - 0.02, H - 0.002, H, "plastic-black-satin", r=0.02, e=0.0008, plane="xy")]
    for sx in (-1, 1):
        for sy in (-1, 1): g.append(board("leg", (sx * (w - 0.012), sy * (d - 0.012), 0.05), (sx * (w - 0.040), sy * (d - 0.040), H - 0.022), P, "z", 0.002, 3 + sx + 2 * sy)); g += [place(turned("c", [(0, -0.009), (0.021, -0.009), (0.025, -0.006), (0.025, 0.006), (0.021, 0.009), (0, 0.009)], "rubber-black", 16, role="dynamic"), (sx * (w - 0.026), sy * (d - 0.026), 0.025), (1, 0, 0)), rod("c", [(sx * (w - 0.026), sy * (d - 0.026), 0.03), (sx * (w - 0.026), sy * (d - 0.026), 0.055)], 0.007, "metal-nickel-brushed", 8)]
        g += [board("side", (sx * (w - 0.016), -d + 0.04, 0.70), (sx * (w - 0.030), d - 0.04, H - 0.022), P, "y", 0.001, 9 + sx)]
    g += [board("back", (-w + 0.03, d - 0.030, 0.70), (w - 0.03, d - 0.016, H - 0.022), P, "x", 0.001, 12), board("drawer", (-w + 0.042, -d + 0.010, 0.704), (w - 0.042, -d + 0.028, H - 0.026), P, "x", 0.003, 13), rod("h", [(-0.05, -d + 0.012, 0.75), (-0.05, -d - 0.006, 0.75), (0.05, -d - 0.006, 0.75), (0.05, -d + 0.012, 0.75)], 0.004, "metal-nickel-brushed", 8)]
    for z in (0.40, 0.25, 0.10):
        for sy in (-1, 1): g.append(board("rail", (-w + 0.02, sy * (d - 0.018), z), (w - 0.02, sy * (d - 0.034), z + 0.030), P, "x", 0.002, int(z * 100) + sy))
        for i in range(5 if z > 0.3 else 0): g.append(board("slat", (-w + 0.03, -d + 0.045 + i * 0.062, z + 0.012), (w - 0.03, -d + 0.087 + i * 0.062, z + 0.024), P, "x", 0.0015, 40 + i))
    for k, z in enumerate((0.25, 0.10)):                  # bottles lying on the two lower racks
        for i in range(3): q = (-0.09 + 0.09 * i); b = turned("b", [(0, 0), (0.034, 0), (0.0365, 0.004), (0.0365, 0.19), (0.030, 0.215), (0.0145, 0.24), (0.0145, 0.292), (0, 0.293)], "glass-bottle-dark" if (ROOT / "materials/glass-bottle-dark").exists() else "plastic-black-gloss", 16, role="dynamic"); g.append(place(b, (q, 0.145, z + 0.030 + 0.0365), (0, -1, 0)))
    fuse("cart", g)


def fridge(w, d, h, split=None):
    """A small fridge: black body, steel doors with a black cap and a black grip along the edge."""
    B = "enamel-black-pebble"; x, yb, yf, y1 = w / 2, -d / 2 + 0.055, -d / 2, d / 2; ix = x - 0.035; back = y1 - 0.055; cells = [(0.075, (split or h) - 0.045)] + ([(split + 0.03, h - 0.05)] if split else [])
    body = box("body", (-x, yb, 0.022), (x, y1, h - 0.004), B, 0.005); p = [body]
    for a, b in cells: cut(body, (-ix - 0.001, yb - 0.05, a - 0.001), (ix + 0.001, back + 0.002, b + 0.001)); p.append(liner(ix, a, b, yb - 0.0004, back))
    p.append(A.solid("cap", -x, x, yf + 0.004, y1, h - 0.024, h, BLACK, r=0.012, e=0.006, plane="xy")); p += [shift(turned("foot", [(0, 0), (0.016, 0), (0.016, 0.02), (0, 0.022)], "rubber-black", 12), (sx * (x - 0.05), sy * (d / 2 - 0.08), 0)) for sx in (-1, 1) for sy in (-1, 1)]
    fuse("body", p, "shell") if False else fuse("body", p); lo, hi = cells[0]; zs = [lo + (hi - lo) * q for q in ((0.36, 0.68) if hi - lo > 0.5 else (0.5,))]
    s = [q for z in zs for q in wires(ix - 0.008, yb + 0.05, back - 0.02, z, 11)]; fuse("shelves", s)["role"] = "dynamic"
    l = A.solid("light", -0.03, 0.03, back - 0.06, back - 0.01, hi - 0.001, hi - 0.004, "bulb-warm", r=0.006, e=0.001, plane="xy", role="light"); l["lamp"] = "inside"
    for n, a, b in (("door", 0.045, (split or h) - (0.004 if split else 0.030)),) + ((("freezer-door", split + 0.004, h - 0.030),) if split else ()):
        g = [box("d", (-x, yf + 0.004, a), (x, yb - 0.007, b), BLACK, 0.004, role="dynamic"), A.solid("s", -x + 0.001, x - 0.001, a + 0.012, b - (0.028 if n == "door" else 0.004), yf + 0.005, yf, STEEL, r=0.006, e=0.002, role="dynamic")]
        g.append(A.solid("grip", -x + 0.004, x - 0.004, b - 0.027, b - 0.002, yf + 0.006, yf - 0.004, BLACK, r=0.008, e=0.004, role="dynamic") if n == "door" else A.solid("grip", -x + 0.004, x - 0.004, a + 0.001, a + 0.013, yf + 0.006, yf - 0.003, BLACK, r=0.004, e=0.002, role="dynamic"))
        bins = [(a + (b - a) * q, 0.05) for q in ((0.10, 0.45) if b - a > 0.5 else (0.12,))]; g += inner(x - 0.004, a + 0.004, b - 0.004, yb - 0.0075, bins, deep=0.075); hang(fuse(n, g), (-x + 0.008, yb - 0.012, (a + b) / 2))


def barrel():
    """A used wine barrel: 26 oak staves, galvanized hoops, dark head."""
    H, R0, R1, N = 0.89, 0.275, 0.342, 26; r = lambda z: R0 + (R1 - R0) * (1 - ((z - H / 2) / (H / 2)) ** 2); rnd = random.Random(3); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); Zs = [H * i / 16 for i in range(17)]
    for k in range(N):
        a0, a1 = math.tau * k / N, math.tau * (k + 1) / N; u, v = rnd.random(), rnd.random(); off = [a0 + 0.004, a0 + (a1 - a0) * .33, a0 + (a1 - a0) * .67, a1 - 0.004]; dr = rnd.uniform(-.0012, .0012); G = [[bm.verts.new(((r(z) + dr + (0 if 0 < i < 3 else -.0012)) * math.cos(a), (r(z) + dr + (0 if 0 < i < 3 else -.0012)) * math.sin(a), z)) for i, a in enumerate(off)] for z in Zs]
        cols = [bm.verts.new(((r(z) - .010) * math.cos(a1), (r(z) - .010) * math.sin(a1), z)) for z in Zs]; first = [bm.verts.new(((r(z) - .010) * math.cos(a0), (r(z) - .010) * math.sin(a0), z)) for z in Zs]
        for i in range(16):
            row = [first] ; q0 = [first[i], *G[i], cols[i]]; q1 = [first[i + 1], *G[i + 1], cols[i + 1]]
            for j in range(5):
                f = bm.faces.new((q0[j], q0[j + 1], q1[j + 1], q1[j]))
                for l, (z, w) in zip(f.loops, ((Zs[i], j), (Zs[i], j + 1), (Zs[i + 1], j + 1), (Zs[i + 1], j))): l[uv].uv = (z / .9 + u, w * .016 / .9 + v)
    staves = finish("staves", bm, "wood-barrel-oak", "shell", 40, hard=False, fix=False)
    p = [staves, turned("rim", [(R0 - .002, H), (R0 - .024, H), (R0 - .026, H - .035)], "wood-barrel-oak", 52), turned("rim", [(R0 - .026, .035), (R0 - .024, 0), (R0 - .002, 0)], "wood-barrel-oak", 52)]
    p += [slab("head", [((R0 - .025) * math.cos(a), (R0 - .025) * math.sin(a)) for a in (math.tau * i / 52 for i in range(52))], H - .050, H - .030, "wood-antique-dark", .0008, strips=[-.16, -.08, 0, .08, .16], seed=5)]
    for z, w in ((.022, .040), (.105, .034), (.235, .036), (H - .235, .036), (H - .105, .034), (H - .022, .040)): a, b = z - w / 2, z + w / 2; p.append(turned("hoop", [(r(a) + .0005, a), (r(a) + .0032, a + .001), (r(z) + .0034, z), (r(b) + .0032, b - .001), (r(b) + .0005, b)], "metal-zinc-gray", 78, role="shell"))
    for z in (.105, .235, H - .235, H - .105): p += [place(turned("rivet", [(.005, 0), (.0035, .002), (0, .003)], "metal-zinc-gray", 8, role="dynamic"), ((r(z) + .003) * math.cos(a), (r(z) + .003) * math.sin(a), z), (math.cos(a), math.sin(a), 0)) for a in (-1.2, -1.15)]
    p.append(place(turned("bung", [(0, .001), (.017, .001), (.022, .0012), (.024, 0)], "rubber-black", 18, role="dynamic"), (0, -R1 - .0002, H * .47), (0, -1, 0))); fuse("barrel", p)


def rocker():
    """Red brown rocking chair: turned posts, five slats, flat arms, a woven rush seat."""
    M = "wood-russet-varnished"; g = []; Zr = lambda y: .018 + .16 * (y / .43) ** 2 * .55; run = [(y, Zr(y)) for y in [(-.40 + .84 * i / 14) for i in range(15)]]
    for s in (-1, 1): g.append(shift(ribbon("rocker", [(s * .245, y, z) for y, z in run], .026, .034, M, bevel=.004), (0, 0, 0)))
    post = lambda x, a, b, seed: rod("post", bend([a, *[tuple(Vector(a).lerp(Vector(b), t)) for t in (.15, .3, .5, .7, .85)], b], 2), [.017, .019, .016, .018, .019, .018, .018, .018, .019, .017, .015, .018, .017], M, 12, role="shell")
    for s in (-1, 1): g += [post(s, (s * .245, -.235, Zr(-.235) + .008), (s * .250, -.235, .655), 1), post(s, (s * .235, .185, Zr(.185) + .008), (s * .235, .335, 1.075), 2), shift(turned("knob", [(.012, 0), (.018, .010), (.016, .024), (0, .032)], M, 14), (s * .235, .336, 1.072))]
    for z, y in ((.17, -.235), (.27, -.235), (.20, .195)): g.append(rod("rung", [(-.245, y, z), (-.12, y, z), (.12, y, z), (.245, y, z)], [.008, .012, .012, .008], M, 10, role="shell"))
    for s in (-1, 1): g += [rod("rung", [(s * .245, -.235, z), (s * .240, -.02, z), (s * .238, .20, z)], [.008, .011, .008], M, 10, role="shell") for z in (.20, .30)]
    for s in (-1, 1):
        a = slab("arm", rounded([(-.052, -.30), (.052, -.30), (.038, .24), (-.030, .24)], .02, 4), .655, .678, M, .006); grain(a, "y", 4 + s); g.append(shift(a, (s * .262, 0, 0)))
    y_ = lambda z: .185 + (z - Zr(.185)) * .150 / (1.075 - Zr(.185))
    for z, h in ((.985, .085), (.56, .050)): b = board("rail", (-.232, -.010, 0), (.232, .010, h), M, "x", .004, int(z * 10)); spin(b, -9, "X"); g.append(shift(b, (0, y_(z) + .008, z - h / 2)))
    for i in range(6): x = -.165 + .066 * i; g.append(shift(spin(board("slat", (x - .020, -.005, 0), (x + .020, .005, .37), M, "z", .003, 20 + i), -9, "X"), (0, y_(.58), .578)))
    N = 24; W, D = .235, .215; bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new((-W + 2 * W * i / N, -D - .01 + (2 * D) * j / N, .435 - .018 * (1 - max(abs(i / N * 2 - 1), abs(j / N * 2 - 1)) ** 2) - .030 * (1 if max(abs(i / N * 2 - 1), abs(j / N * 2 - 1)) > .999 else 0))) for i in range(N + 1)] for j in range(N + 1)]
    for j in range(N):
        for i in range(N):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[lay].uv = (a / N, b / N)
    seat = finish("seat", bm, "rush-seat-natural", "shell", 60, hard=False, fix=False); under = box("under", (-W + .004, -D - .006, .398), (W - .004, D - .014, .409), "rope-jute", .003)
    for a, b in (((-W, -D - .01), (W, -D - .01)), ((-W, D - .01), (W, D - .01)), ((-W, -D), (-W, D - .01)), ((W, -D), (W, D - .01))): g.append(rod("edge", [(*a, .418), (*b, .418)], .016, "rope-jute", 10, role="shell"))
    o = fuse("chair", g + [seat, under]); zmin = min(v.co.z for v in o.data.vertices); shift(o, (0, 0, -zmin)); ys = [v.co.y for v in o.data.vertices]; shift(o, (0, -(min(ys) + max(ys)) / 2, 0))


def pool_table():
    """A game table under a brown vinyl cover, with the balls in their rack at both ends."""
    X, Y, H = 1.08, .56, .81; g = []; K = "enamel-black-cabinet"
    g += [box("body", (-X + .07, -Y + .06, .50), (X - .07, Y - .06, H - .02), K, .008), box("beam", (-X + .16, -.10, .22), (X - .16, .10, .50), K, .006)]
    for s in (-1, 1):
        e = extrude("end", [(-.36, 0), (-.30, 0), (-.27, .03), (0, .055), (.27, .03), (.30, 0), (.36, 0), (.33, .52), (-.33, .52)], .05, K, "x", (X - .20) if s > 0 else (-X + .15), .003); g.append(e)
        xf = s * (X - .149); g.append(box("tray", (xf - s * .02, -.16, .395), (xf + s * .003, .16, .480), "plastic-black-matte", .004))
        col = ["c6a12a", "24407e", "b3262b", "4a2c5e", "c4601f", "1f5b3a", "6e1f26", "17171a", "e4ddca", "cfc9b6"]
        for i in range(8): b = lathe("ball", [(.0265 * math.sin(math.pi * k / 12), -.0265 * math.cos(math.pi * k / 12)) for k in range(13)], f"paint-{col[(i * 3 + (s > 0)) % 10]}", segments=18, role="dynamic"); smooth(b, 80); world_uv(b); g.append(shift(b, (xf + s * .012, -.093 + (i % 4) * .062, .418 + (i // 4) * .048)))
    fuse("table", g)
    # the cover lies on the rails and hangs down with soft folds, fullest at the corners
    n, m, k = 64, 36, 9; per = []; r = .035
    for i in range(n): per.append((-X + 2 * X * i / n, -Y))
    for i in range(m): per.append((X, -Y + 2 * Y * i / m))
    for i in range(n): per.append((X - 2 * X * i / n, Y))
    for i in range(m): per.append((-X, Y - 2 * Y * i / m))
    N = len(per); s_ = [0]
    for a, b in zip(per, per[1:]): s_.append(s_[-1] + math.dist(a, b))
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); nz = lambda *p: noise.noise(Vector(p)); top = {}; R = []
    for q, (inset, z) in enumerate(((.10, H + .002), (.03, H + .001), (.008, H - .008), (0, H - .03))): R.append([bm.verts.new((x * (1 - inset / X), y * (1 - inset / Y), z + .003 * nz(x * 3, y * 3, 1))) for x, y in per])
    for j in range(1, k + 1):
        t = j / k; row = []
        for i, (x, y) in enumerate(per):
            c = max(0, 1 - math.hypot(X - abs(x), Y - abs(y)) / .16); L_ = math.hypot(x, y); nx, ny = (0, math.copysign(1, y)) if abs(abs(y) - Y) < 1e-6 else (math.copysign(1, x), 0)
            if c > 0: nx, ny = (Vector((nx, ny)) * (1 - c) + Vector((math.copysign(.71, x), math.copysign(.71, y))) * c).normalized()
            f = t * (.004 + .022 * nz(s_[i] * 4.2, 3, 7) + .014 * nz(s_[i] * 11, 5, 2)) + t * c * .012 - t * (1 - c) * .004; row.append(bm.verts.new((x + nx * f, y + ny * f, H - .03 - t * (.165 + .012 * nz(s_[i] * 2, 9, 1) + .05 * c))))
        R.append(row)
    for a, b in zip(R, R[1:]):
        for i in range(N): bm.faces.new((a[i], b[i], b[(i + 1) % N], a[(i + 1) % N]))
    G = [[bm.verts.new(((-X + 2 * X * i / n) * (1 - .10 / X) if 0 < i < n else 0, (-Y + 2 * Y * j / m) * (1 - .10 / Y), H + .002 + .003 * nz((-X + 2 * X * i / n) * 3, (-Y + 2 * Y * j / m) * 3, 1) + .004 * max(0, nz((-X + 2 * X * i / n) * 7, (-Y + 2 * Y * j / m) * 2, 4)) + .0035 * math.exp(-((((-X + 2 * X * i / n) % .52) - .26) / .012) ** 2))) for i in range(n + 1)] for j in range(m + 1)]
    for i in range(n): G[0][i] = R[0][i]; G[m][n - i] = R[0][n + m + i]
    for j in range(m): G[j][n] = R[0][n + j]; G[m - j][0] = R[0][2 * n + m + j]
    for j in range(m):
        for i in range(n): bm.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.normal_update()
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops: c = l.vert.co; l[lay].uv = ((c.x, c.y) if ax == 2 else (c.x, c.z) if ax == 1 else (c.y, c.z)); l[lay].uv /= .5
    o = finish("cover", bm, "vinyl-cover-brown", "shell", 60, hard=False, fix=False); lo = [min(v.co[i] for v in o.data.vertices) for i in range(2)]; hi = [max(v.co[i] for v in o.data.vertices) for i in range(2)]; print("cover", lo, hi)


def bookcase():
    M = CHERRY; W, D, H = .66, .27, .78; w, d = W / 2, D / 2; g = [board("side", (s * w, -d, 0), (s * (w - .018), d, H), M, "z", .002, 2 + s) for s in (-1, 1)]
    g += [board("shelf", (-w + .018, -d + .005, z), (w - .018, d - .008, z + .018), M, "x", .0015, int(z * 100)) for z in (.10, .44)] + [board("back", (-w + .018, d - .008, .10), (w - .018, d - .002, H - .10), M, "x", 0, 9), board("kick", (-w + .018, -d + .02, 0), (w - .018, -d + .034, .10), M, "x", .001, 8), board("rail", (-w + .018, d - .026, H - .10), (w - .018, d - .008, H - .02), M, "x", .002, 7)]; fuse("bookcase", g)


def legs4(w, d, z, t, mat, taper=.75):
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = board("leg", (sx * w, sy * d, 0), (sx * (w - t), sy * (d - t), z), mat, "z", .003, 11 + sx + 2 * sy)
            for v in o.data.vertices:
                k = 1 - (1 - taper) * max(0, 1 - v.co.z / (z * .3)); v.co.x = sx * w + (v.co.x - sx * w) * k; v.co.y = sy * d + (v.co.y - sy * d) * k
            out.append(o)
    return out


def knobs(at): return [place(turned("knob", [(.004, 0), (.004, .010), (.011, .014), (.012, .020), (.008, .025), (0, .026)], "metal-nickel-brushed", 14, role="dynamic"), p, (0, -1, 0)) for p in at]


def mission(W, D, H, drawers):
    """Cherry table with a top of angled veneer, open in the middle, and drawers below."""
    M = CHERRY; w, d = W / 2, D / 2; g = legs4(w - .025, d - .025, H - .024, .045, M); e = .045
    g += [board("edge", (-w, -d, H - .024), (w, -d + e, H), M, "x", .004, 1), board("edge", (-w, d - e, H - .024), (w, d, H), M, "x", .004, 2), board("edge", (-w, -d + e, H - .024), (-w + e, d - e, H), M, "y", .004, 3), board("edge", (w - e, -d + e, H - .024), (w, d - e, H), M, "y", .004, 4)]
    n = max(2, round((W - 2 * e) / .28)); L_ = (W - 2 * e) / n                                                     # veneer that points left and right in turn
    for i in range(n):
        for j in (0, 1):
            y0, y1 = (-d + e, 0) if j == 0 else (0, d - e); f = box("v", (-w + e + i * L_, y0, H - .02), (-w + e + (i + 1) * L_, y1, H - .0008), M, 0); a = math.radians(32 if (i + j) % 2 else -32); size = material_spec(M).get("size_m", [1, 1]); u = f.data.uv_layers.new(name="UVMap")
            for l in f.data.loops: c = f.data.vertices[l.vertex_index].co; u.data[l.index].uv = ((c.x * math.cos(a) + c.y * math.sin(a)) / size[0] + i * .37, (c.y * math.cos(a) - c.x * math.sin(a)) / size[1] + j * .21)
            g.append(f)
    for s in (-1, 1): g += [board("apron", (-w + .06, s * (d - .032), H - .080), (w - .06, s * (d - .046), H - .024), M, "x", .002, 5 + s), board("apron", (s * (w - .032), -d + .06, H - .080), (s * (w - .046), d - .06, H - .024), M, "y", .002, 8 + s)]
    z0, z1 = .125, .255; x = w - .035; g += [board("box", (-x, -d + .036, z1 - .016), (x, d - .034, z1), M, "x", .002, 20), board("box", (-x, -d + .044, z0), (x, d - .034, z0 + .014), M, "x", .001, 21), board("box", (-x, d - .05, z0), (x, d - .036, z1), M, "x", 0, 22)] + [board("box", (s * x, -d + .044, z0), (s * (x - .014), d - .036, z1), M, "y", .001, 23 + s) for s in (-1, 1)]
    q = (2 * x - .012 * (drawers + 1)) / drawers; at = []
    for i in range(drawers): a = -x + .012 + i * (q + .012); g.append(board("drawer", (a + .003, -d + .034, z0 + .006), (a + q - .003, -d + .052, z1 - .020), M, "x", .004, 30 + i)); at.append((a + q / 2, -d + .034, (z0 + z1) / 2 - .006))
    fuse("table", g + knobs(at))


def corner_shelf():
    """Tall black corner shelf with a scalloped frame and pine boards at the back."""
    S, H, K = .56, 1.92, "paint-black-wood"; h = S / 2; g = []; n = 5
    for ax in (0, 1):
        for i in range(n): a, b = -h + .02 + (S - .021 - .011 * ax) * i / n, -h + .02 + (S - .021 - .011 * ax) * (i + 1) / n; g.append(board("back", *(((a, h - .012, .04), (b, h - .001, H - .02)) if ax == 0 else ((h - .012, a, .04), (h - .001, b, H - .02))), PINE, "z", .003, 5 * ax + i))
    tri = [(h - .012, h - .012), (-h + .02, h - .012), (-h + .02, h - .075), (h - .075, -h + .02), (h - .012, -h + .02)]
    for z in (.10, .47, .82, 1.16, 1.50, 1.88): g.append(slab("shelf", tri[::-1], z, z + .020, K, .003))
    for p, q in (((-h, h - .08), (-h + .02, h)), ((h - .08, -h), (h, -h + .02))): g.append(box("side", (*p, 0), (*q, H), K, .003))
    d = Vector((1, -1)).normalized(); a0 = Vector((-h + .012, h - .083))                                       # face frame across the corner
    L_ = (Vector((h - .083, -h + .012)) - a0).length; w = lambda z: .045 + .014 * math.cos(z * math.tau / .34)
    for flip in (0, 1):
        pts = [(0, .02), *[(w(z), z) for z in [.02 + (H - .04) * i / 60 for i in range(61)]], (0, H - .02)]; o = extrude("face", pts, .016, K, "y", 0, 0)
        for v in o.data.vertices: x = v.co.x if not flip else L_ - v.co.x; c = a0 + d * x + Vector((-.707, -.707)) * (.016 - v.co.y); v.co.x, v.co.y = c.x, c.y
        if flip: o.data.flip_normals()
        g.append(o)
    c0 = extrude("crown", [(0, 0), (L_, 0), (L_, .07), (L_ * .5, .03), (0, .07)][::-1], .016, K, "y", 0)
    for v in c0.data.vertices: c = a0 + d * v.co.x + Vector((-.707, -.707)) * (.016 - v.co.y); v.co.x, v.co.y, v.co.z = c.x, c.y, H - v.co.z - .0005
    g.append(c0); fuse("shelf", g)


def sled():
    """An old wooden sled with iron runners that leans against the wall."""
    M = "wood-antique-gold" if False else "wood-plank-rustic"; g = []
    for i, x in enumerate((-.115, -.057, 0, .057, .115)): g.append(board("slat", (x - .024, -.006, .10 + .02 * abs(i - 2)), (x + .024, .006, 1.02 - .035 * abs(i - 2)), M, "z", .003, i))
    g += [board("bar", (-.20, .006, z), (.20, .026, z + .038), M, "x", .003, 10 + int(z * 9)) for z in (.24, .55)] + [board("steer", (-.24, -.028, .86), (.24, -.006, .905), M, "x", .008, 15)]
    for s in (-1, 1): g += [rod("runner", bend([(s * .165, .085, .0), (s * .165, .085, .45), (s * .16, .080, .85), (s * .12, .070, 1.08), (s * .05, .050, 1.16), (0, .045, 1.17)], 5), .0065, IRON, 8), *[rod("stay", [(s * .165, .082, z + .02), (s * .165, .024, z + .02)], .005, IRON, 6) for z in (.24, .55)]]
    g.append(rod("rope", bend([(-.225, -.032, .885), (-.20, -.05, .70), (-.10, -.055, .50), (.04, -.052, .46), (.16, -.05, .62), (.225, -.032, .885)], 6), .0045, "rope-jute", 6)); o = fuse("sled", g); spin(o, -9, "X"); z = min(v.co.z for v in o.data.vertices); ys = [v.co.y for v in o.data.vertices]; shift(o, (0, -(min(ys) + max(ys)) / 2, -z))


def pedestal():
    M = DARKWOOD; R, H = .34, .70; g = [turned("top", [(0, H - .026), (R - .03, H - .026), (R - .012, H - .022), (R, H - .012), (R - .002, H - .003), (R - .010, H), (0, H)], M, 64)]
    uv = g[0].data.uv_layers[0].data; me = g[0].data; sz = material_spec(M).get("size_m", [1, 1])
    for p in me.polygons:
        if abs(p.normal.z) > .8:
            for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv[l].uv = (c.x / sz[0], c.y / sz[1])
    g += [turned("column", [(0, .17), (.030, .17), (.044, .185), (.046, .21), (.030, .235), (.026, .26), (.044, .32), (.050, .37), (.040, .43), (.024, .48), (.022, .51), (.038, .53), (.040, .55), (.026, .57), (.030, .62), (.085, .655), (.090, .674), (0, .674)], M, 32)]
    for k in range(4):
        a = math.radians(45 + 90 * k); u = Vector((math.cos(a), math.sin(a), 0)); line = [(.030, .235), (.085, .245), (.130, .20), (.150, .13), (.190, .065), (.245, .040), (.275, .022), (.265, .012)]; pts = bend([u * r + Vector((0, 0, z)) for r, z in line], 4); g.append(A.sweep("leg", pts, [(x, y) for x, y in rect(.030, .040, .010, 2)], M, scale=lambda t: 1.15 - .45 * t))
        g.append(rod("scroll", bend([u * r + Vector((0, 0, z)) for r, z in ((.045, .30), (.095, .30), (.115, .265), (.095, .24), (.080, .255))], 4), .010, M, 8, role="shell"))
    o = fuse("table", g); z = min(v.co.z for v in o.data.vertices); [setattr(v.co, "z", 0 if v.co.z < .004 + z else v.co.z) for v in o.data.vertices]


def shade_round(rows, mat, ry=1.0, seg=56):
    P = [[(r * math.cos(math.tau * k / seg), r * ry * math.sin(math.tau * k / seg), z) for k in range(seg)] for r, z in rows]; o = L.shell("shade", P, mat, .0012, wrap=True); return o


def brass_lamp():
    """Tall turned brass lamp with a white shade."""
    prof = [(0, 0), (.074, 0), (.076, .006), (.070, .014), (.056, .020), (.052, .032), (.030, .044), (.022, .056), (.034, .072), (.040, .092), (.034, .112), (.018, .126), (.016, .140), (.026, .150), (.026, .158), (.015, .168), (.013, .200), (.020, .235), (.027, .275), (.026, .305), (.015, .330), (.012, .345), (.022, .356), (.022, .364), (.012, .374), (.010, .42), (.010, .455)]
    g = [turned("base", prof, "metal-brass-antique", 40)]; g += L.socket((0, 0, .505), mat=BRASS); g.append(rod("n", [(0, 0, .45), (0, 0, .465)], .010, BRASS, 12)); L.bulb("bulb", (0, 0, .507), size=.9); top = .755; g += [L.harp(.462, top, mat=BRASS)] + L.spider(top, (.112, .112), BRASS, True, .012)
    g.append(shift(turned("finial", [(.004, 0), (.009, .003), (.004, .008), (.009, .018), (0, .028)], BRASS, 14, role="dynamic"), (0, 0, top))); world_uv(fuse("base", g)); shade_round([(.190, .505), (.186, .54), (.175, .62), (.166, .70), (.162, .775)], "fabric-shade-ivory")
    t = [rod("hem", [(r * math.cos(math.tau * k / 48), r * math.sin(math.tau * k / 48), z) for k in range(48)], .0022, "tape-cream", 6, closed=True) for r, z in ((.1905, .506), (.1625, .775))]; fuse("shade-hems", t)


def student_lamp():
    """Brass lamp with two arms under a long oval shade."""
    g = [turned("base", [(0, 0), (.070, 0), (.072, .006), (.060, .014), (.030, .020), (.014, .030), (.010, .040), (.008, .30), (.014, .31), (.008, .32), (.007, .54), (0, .54)], BRASS, 32)]
    for s in (-1, 1): g += [rod("arm", bend([(0, 0, .30), (s * .05, 0, .285), (s * .10, 0, .295), (s * .11, 0, .33)], 5), .005, BRASS, 8), shift(turned("cup", [(0, 0), (.014, 0), (.018, .012), (.012, .02), (.012, .05), (0, .05)], BRASS, 16), (s * .11, 0, .325))]; L.bulb("bulb", (s * .11, 0, .377), size=.72)
    g.append(shift(turned("finial", [(.004, 0), (.010, .004), (.005, .010), (.010, .022), (0, .034)], BRASS, 14, role="dynamic"), (0, 0, .538))); z = .535; g += [rod("spider", [(-.180, 0, z), (.180, 0, z)], .002, BRASS, 5), rod("spider", [(0, -.095, z), (0, .095, z)], .002, BRASS, 5)]; fuse("base", g)
    shade_round([(.220, .355), (.212, .42), (.203, .49), (.198, .545)], "fabric-shade-ivory", .55); t = [rod("hem", [(r * math.cos(math.tau * k / 48), r * .55 * math.sin(math.tau * k / 48), z) for k in range(48)], .0026, "tape-tan", 6, closed=True) for r, z in ((.2205, .356), (.1985, .545))]; fuse("shade-hems", t)


def stove():
    """A little black electric stove made to look like cast iron."""
    K = "metal-black-powder"; W, D, H = .52, .34, .58; w, d = W / 2, D / 2; g = [box("body", (-w + .04, -d + .04, .10), (w - .04, d - .02, H - .03), K, .006), A.solid("top", -w, w, -d, d, H - .030, H, K, r=.03, e=.008, plane="xy"), A.solid("base", -w + .015, w - .015, -d + .01, d - .01, .085, .110, K, r=.02, e=.006, plane="xy")]
    arch = lambda a, b, c, e: [(-a, c), (a, c), (a, b)] + [(a * math.cos(t), b + e * math.sin(t)) for t in (math.pi * i / 14 for i in range(1, 14))] + [(-a, b)]
    g += [extrude("door", arch(.175, .36, .135, .125), .016, K, "y", -d + .026, .002), extrude("glass", arch(.135, .345, .180, .095), .006, "screen-black-gloss", "y", -d + .0225, 0)]
    for x in (-.068, 0, .068): g.append(box("bar", (x - .005, -d + .018, .18), (x + .005, -d + .024, .345 + .095 * (1 - (x / .135) ** 2) ** .5), K, .002))
    g.append(box("bar", (-.135, -d + .018, .30), (.135, -d + .024, .312), K, .002)); g.append(place(turned("k", [(0, 0), (.006, 0), (.006, .014), (.012, .018), (.010, .03), (0, .032)], "metal-nickel-antique", 12, role="dynamic"), (.158, -d + .026, .30), (0, -1, 0)))
    for sx in (-1, 1):
        for sy in (-1, 1): g.append(rod("leg", bend([(sx * (w - .05), sy * (d - .05), .10), (sx * (w - .028), sy * (d - .035), .065), (sx * (w - .045), sy * (d - .045), .025), (sx * (w - .025), sy * (d - .03), .0065)], 4), [.018] * 5 + [.012] * 4 + [.009] * 4, K, 8, role="shell"))
    o = fuse("stove", g); z = min(v.co.z for v in o.data.vertices); shift(o, (0, 0, -z))


def lantern():
    g = []; K, WOOD = "metal-zinc-gray", "wood-gray-weathered"; w = .062
    for s in (-1, 1):
        for q in (-1, 1): g.append(board("post", (s * w, q * w, .018), (s * (w - .014), q * (w - .014), .19), WOOD, "z", .002, 3 + s + 2 * q))
    g += [box("base", (-w - .008, -w - .008, 0), (w + .008, w + .008, .018), WOOD, .003), box("cap", (-w - .008, -w - .008, .19), (w + .008, w + .008, .200), K, .002), L.prism("roof", [(.200, .066, .066), (.235, .040, .040), (.242, .030, .030), (.256, .030, .030), (.262, .034, .034), (.268, .010, .010)], K, r=.002)]
    for a in range(4):
        for f in (1, -1): b = rod("x", [(-(w - .014) * f, -w + .005, .02), ((w - .014) * f, -w + .005, .188)], .0028, K, 5); g.append(spin(b, 90 * a))
    g.append(rod("ring", [(.026 * math.cos(math.tau * k / 20), 0, .292 + .026 * math.sin(math.tau * k / 20)) for k in range(20)], .002, K, 5, closed=True)); g.append(shift(turned("candle", [(0, 0), (.022, 0), (.022, .075), (.018, .078), (0, .074)], "paint-e8e0cc", 20, role="dynamic"), (0, 0, .018))); fuse("lantern", g)


def kettle():
    K = "iron-black-satin"; g = [turned("pot", [(0, 0), (.062, 0), (.074, .006), (.084, .018), (.0915, .034), (.094, .048), (.0935, .062), (.090, .078), (.082, .094), (.070, .106), (.056, .113), (.048, .115), (.046, .120), (.025, .125), (0, .128)], K, 32), shift(turned("k", [(.004, 0), (.004, .008), (.011, .014), (.008, .024), (0, .026)], K, 14, role="dynamic"), (0, 0, .127)), rod("spout", bend([(.080, 0, .055), (.115, 0, .070), (.130, 0, .105), (.148, 0, .118)], 4), [.017] * 5 + [.013] * 4 + [.009] * 4, K, 10), rod("handle", bend([(-.062, 0, .105), (-.070, 0, .165), (-.035, 0, .215), (.035, 0, .215), (.070, 0, .165), (.062, 0, .105)], 5), .0042, K, 8)]; o = fuse("kettle", g); shift(o, (-.027, 0, 0))


def news_stand():
    """Folding stand of oak slats with an old newspaper over its front rail."""
    M = "wood-tan-natural"; g = []; h = .95; a = 15
    for s in (-1, 1): p = board("leg", (s * .225, -.010, 0), (s * .200, .010, h), M, "z", .003, 2 + s); spin(p, a, "X") if False else spin(p, -a, "X"); g.append(p); q = board("leg", (s * .198, -.009, 0), (s * .175, .009, .80), M, "z", .003, 6 + s); spin(q, a, "X"); g.append(shift(q, (0, .40, .0)))
    P = lambda y, z: (y * math.cos(math.radians(a)) + z * math.sin(math.radians(a)), z * math.cos(math.radians(a)) - y * math.sin(math.radians(a)))
    def rail(z0, z1, y0=-.024, y1=-.010, seed=1, m=M, x=.225): b = board("rail", (-x, y0, z0), (x, y1, z1), m, "x", .003, seed); return spin(b, -a, "X")
    g += [rail(.86, .93, seed=3), rail(.62, .66, seed=4), rail(.30, .335, seed=5)] + [spin(board("slat", (x - .014, -.014, .64), (x + .014, -.004, .90), M, "z", .002, 9 + i), -a, "X") for i, x in enumerate((-.075, .075))]
    g += [spin(box("cloth", (-.198, -.003, .60), (.198, .001, .90), "paint-1f6480", .001), -a, "X"), rod("pin", [(-.225, *P(0, .74)), (.225, *P(0, .74))], .006, "metal-nickel-brushed", 8)]
    rows = [[(x, *P(-.027 - .010 * math.exp(-((z - .63) / .03) ** 2) - .012 * math.sin((.63 - z) * 9) * (z < .60), z + .0)) for x in (-.175 + .35 * i / 10 for i in range(11))] for z in (.63 - .45 * j / 12 for j in range(12, -1, -1))]
    s = sheet("paper", rows, "paper-newsprint-old", .0012, uv=[[(i / 10 * .35, j / 12 * .45) for i in range(11)] for j in range(13)]); g.append(s); o = fuse("stand", g); ys = [v.co.y for v in o.data.vertices]; z = min(v.co.z for v in o.data.vertices); shift(o, (0, -(min(ys) + max(ys)) / 2, -z))


def globe():
    """A globe of thin plywood pieces, as from a kit."""
    M, B = "wood-pine-pale", "wood-antique-gold"; g = []; c = Vector((0, 0, .205)); R = .085; n = 28; oc = lathe("ocean", [(R * math.sin(math.pi * k / 14), -R * math.cos(math.pi * k / 14)) for k in range(15)], "paint-d8d4c8", segments=28); smooth(oc, 80); world_uv(oc); g.append(shift(oc, c))
    bm = bmesh.new()                                          # land: patches of a finer ball where a noise is high
    N, K = 96, 48; pt = lambda i, j, r: Vector((r * math.sin(math.pi * j / K) * math.cos(math.tau * i / N), r * math.sin(math.pi * j / K) * math.sin(math.tau * i / N), -r * math.cos(math.pi * j / K)))
    V = {}
    def v(i, j): i %= N; return V.setdefault((i, j), bm.verts.new(pt(i, j, R + .0022))) if (i, j) not in V else V[(i, j)]
    for j in range(3, K - 3):
        for i in range(N):
            if noise.noise(pt(i + .5, j + .5, 1) * 2.1 + Vector((3, 1, 5))) > .10: bm.faces.new((v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)))
    for _ in range(4):
        edge = {q: [e.other_vert(q).co.copy() for e in q.link_edges if e.is_boundary] for q in bm.verts if q.is_boundary}
        for q, near in edge.items(): q.co = (q.co + sum(near, Vector()) / len(near)).normalized() * (R + .0022)
    land = finish("land", bm, "wood-chair-orange", "shell", 80, hard=False, fix=False); world_uv(land); g.append(shift(land, c))
    hoop_ = lambda r, w, t: turned("hoop", [(r, -w), (r + t, -w), (r + t, w), (r, w), (r, -w)], M, 56); h = hoop_(.094, .006, .012); g.append(shift(spin(h, 90, "X"), c)); h = hoop_(.094, .003, .020); g.append(shift(spin(h, 0), c))
    for a in range(0, 360, 20): u = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a)))); g.append(place(turned("t", [(0, 0), (.004, 0), (.004, .004), (0, .004)], M, 8, role="dynamic"), c + u * .105, u))
    g += [turned("base", [(0, 0), (.072, 0), (.072, .008), (.060, .008), (.060, .030), (.074, .030), (.074, .038), (.040, .038), (.040, .052), (.018, .054), (.014, .100), (0, .100)], M, 44), place(turned("gear", [(0, 0), (.024, 0), (.024, .005), (0, .005)], M, 14, role="dynamic"), (.02, -.050, .075), (0, -1, 0)), place(turned("gear", [(0, 0), (.016, 0), (.016, .005), (0, .005)], M, 10, role="dynamic"), (-.018, -.055, .085), (0, -1, 0))]; fuse("globe", g)


def ferris():
    M = "wood-pine-pale"; g = []; c = (0, 0, .115); R = .078
    for y in (-.016, .016):
        for r, t in ((R, .004), (R * .62, .003)): g.append(shift(spin(turned("ring", [(r - t, -.0012), (r, -.0012), (r, .0012), (r - t, .0012), (r - t, -.0012)], M, 40), 90, "X"), (0, y, c[2])))
        for k in range(8): a = math.tau * k / 8; g.append(rod("spoke", [(0, y, c[2]), (R * math.cos(a), y, c[2] + R * math.sin(a))], .0016, M, 4))
    for k in range(8): a = math.tau * k / 8 + .39; x, z = R * math.cos(a), c[2] + R * math.sin(a); g += [rod("axle", [(x, -.018, z), (x, .018, z)], .0014, M, 4), box("car", (x - .009, -.012, z - .020), (x + .009, .012, z - .008), M, .001, role="dynamic")]
    for s in (-1, 1): g += [rod("leg", [(0, s * .022, c[2]), (q * .045, s * .024, .006)], .0032, M, 4) for q in (-1, 1)]
    g += [rod("hub", [(0, -.026, c[2]), (0, .026, c[2])], .005, M, 10), box("base", (-.062, -.030, 0), (.062, .030, .007), M, .001)]; o = fuse("wheel", g); o.data.transform(Matrix.Diagonal((1, .6, 1, 1))); o.data.update()


def tram():
    M = "wood-pine-pale"; g = [box("floor", (-.115, -.030, .020), (.115, .030, .026), M, .001), box("roof", (-.120, -.033, .078), (.120, .033, .083), M, .002), box("roof", (-.085, -.018, .083), (.085, .018, .092), M, .002), box("base", (-.125, -.035, 0), (.125, .035, .006), M, .001)]
    for s in (-1, 1): g += [box("side", (-.115, s * .030, .026), (.115, s * .027, .048), M, .0005), box("side", (-.115, s * .030, .071), (.115, s * .027, .078), M, .0005)] + [box("post", (x - .003, s * .030, .048), (x + .003, s * .027, .071), M, 0) for x in [-.112 + .028 * i for i in range(9)]] + [place(turned("w", [(0, 0), (.011, 0), (.011, .004), (0, .004)], M, 14, role="dynamic"), (x, s * .022, .015), (0, s, 0)) for x in (-.07, -.04, .04, .07)] + [box("end", (s * .115, -.030, .026), (s * .112, .030, .055), M, .0005)]
    g += [box("floor", (-.110, -.026, .026), (.110, .026, .0265), "wood-antique-dark", 0), rod("pole", [(0, 0, .092), (.05, 0, .125)], .0016, M, 5), rod("pole", [(.05, -.02, .125), (.05, .02, .125)], .0016, M, 5)]; fuse("tram", g)


def bottle(R, H, mat, label="paint-d9d3c2"):
    g = turned("glass", [(0, .004), (R * .8, 0), (R, .006), (R, H * .60), (R * .86, H * .68), (R * .42, H * .78), (R * .36, H * .84), (R * .36, H * .965), (R * .44, H * .968), (R * .44, H * .99), (R * .36, H), (0, H)], mat, 32); n = 20; rows = [[((R + .0006) * math.sin(a), -(R + .0006) * math.cos(a), z) for a in (-1.2 + 2.4 * i / n for i in range(n + 1))] for z in (H * .16, H * .42)]; fuse("bottle", [g, sheet("label", rows, label, .0005), shift(turned("foil", [(R * .37, 0), (R * .45, .001), (R * .45, H * .03), (R * .37, H * .04), (0, H * .041)], "metal-black-powder", 20), (0, 0, H * .962))]); world_uv(bpy.data.objects["bottle"])


def growler():
    g = [turned("jug", [(0, .003), (.055, 0), (.062, .006), (.062, .140), (.056, .165), (.032, .195), (.018, .212), (.016, .235), (.019, .236), (.019, .246), (0, .247)], "glass-bottle-olive" if False else "plastic-black-gloss", 32), rod("h", bend([(.017, 0, .232), (.040, 0, .238), (.056, 0, .220), (.050, 0, .185), (.044, 0, .180)], 4), .006, "plastic-black-gloss", 8)]; n = 24; g.append(sheet("mark", [[(.0626 * math.sin(a) * 1, -.0626 * math.cos(a), z) for a in (-.5 + i / n for i in range(n + 1))] for z in (.045, .105)], "paint-aeb3ad", .0004)); fuse("jug", g); o = bpy.data.objects["jug"]; xs = [v.co.x for v in o.data.vertices]; shift(o, (-(min(xs) + max(xs)) / 2, 0, 0))


def hexbell(at, along, size, r=.0145):
    """One dumbbell with six-sided rubber heads."""
    x, y, z = at; u = Vector(along); g = [rod("grip", [Vector(at) - u * .065, Vector(at) + u * .065], r, "metal-chrome-brushed", 12)]
    for s in (-1, 1): g.append(place(turned("head", [(0, -.5 * size * 1.1), (size * .80, -.5 * size * 1.1), (size, -.40 * size), (size, .40 * size), (size * .80, .5 * size * 1.1), (0, .5 * size * 1.1)], "rubber-black", 6, 20), Vector(at) + u * s * (.065 + size * .5), u))
    return g


def weight_rack():
    """Black steel rack with three sloping shelves of dumbbells."""
    K = "metal-black-powder"; W, D, H = .76, .46, .84; w, d = W / 2, D / 2; g = []
    for s in (-1, 1): g += [box("foot", (s * w, -d, 0), (s * (w - .05), d, .045), K, .004), extrude("post", [(d - .14, .04), (d - .08, .04), (d - .005, H), (d - .065, H)], .045, K, "x", s * w - (.045 if s > 0 else 0), .003)]
    for k, (z, y) in enumerate(((.24, -.02), (.50, .03), (.76, .08))):
        for q in (-.055, .055): b = box("rail", (-w + .04, q - .020, -.004), (w - .04, q + .020, .004), K, .002); lip = box("lip", (-w + .04, q - .022, 0), (w - .04, q - .018, .018), K, .001); g += [shift(spin(t, 16, "X"), (0, y, z)) for t in (b, lip)]
        for s in (-1, 1): g.append(box("arm", (s * (w - .045), y - .09, z - .035), (s * (w - .005), d - .05, z - .002), K, .002))
        size = (.058, .050, .040)[k]; n = (4, 5, 6)[k]
        for i in range(n): x = -w + .10 + (W - .20) * i / (n - 1); g += [spin(t, 16, "X", (x, y, z)) for t in hexbell((x, y, z + size * .87 + .006), (0, 1, 0), size)]
    fuse("rack", g)


def weight_bench():
    """A folding black weight bench, laid flat."""
    K = "metal-black-powder"; V_ = "vinyl-black"; g = []
    for lo, hi in (((-.13, -.10, .40), (.13, .60, .455)), ((-.13, -.42, .40), (.13, -.13, .455))): g.append(soft.block("pad", lo, hi, .018, V_, .05, lambda p: Vector((p.x, p.y, p.z + (.006 * (1 - (p.x / .13) ** 2) if p.z > .44 else 0)))))
    g += [box("spine", (-.025, -.45, .355), (.025, .56, .400), K, .004), box("foot", (-.24, .53, 0), (.24, .58, .045), K, .004), box("foot", (-.20, -.50, 0), (.20, -.45, .045), K, .004), extrude("leg", [(.44, .36), (.50, .36), (.58, .03), (.53, .03)], .05, K, "x", -.025, .003), extrude("leg", [(-.36, .36), (-.42, .36), (-.50, .03), (-.45, .03)], .05, K, "x", -.025, .003)]
    for y, z in ((-.52, .36), (-.56, .20)): g += [rod("bar", [(-.17, y, z), (.17, y, z)], .010, K, 10)] + [place(turned("roll", [(.012, -.055), (.036, -.055), (.040, -.045), (.040, .045), (.036, .055), (.012, .055)], "rubber-mat-black", 18), (s * .11, y, z), (1, 0, 0)) for s in (-1, 1)]
    g += [box("arm", (-.018, -.56, .19), (.018, -.52, .37), K, .003), box("arm", (-.018, -.53, .35), (.018, -.44, .385), K, .003)]; o = fuse("bench", g); ys = [v.co.y for v in o.data.vertices]; shift(o, (0, -(min(ys) + max(ys)) / 2, 0))


def pendant():
    """A zinc lantern on a chain under the joists."""
    K = "metal-zinc-gray"; w = .080; g = [turned("canopy", [(0, -.022), (.030, -.022), (.055, -.012), (.060, 0), (0, 0)], K, 32)]; z = -.022
    while z > -.165: k = round(-z * 1000) // 22; g.append(rod("link", [(.0075 * math.cos(t) * (1 if k % 2 else 0), .0075 * math.cos(t) * (0 if k % 2 else 1), z - .013 + .015 * math.sin(t)) for t in (math.tau * i / 10 for i in range(10))], .0018, K, 5, closed=True)); z -= .022
    T, B = -.225, -.445; g += [L.prism("roof", [(T, .098, .098), (T + .008, .098, .098), (T + .040, .045, .045), (T + .055, .042, .042), (T + .060, .012, .012)], K, r=.003), L.prism("floor", [(B - .012, .088, .088), (B, .092, .092)], K, r=.003), rod("eye", [(0, 0, T + .058), (0, 0, T + .070)], .005, K, 8)]
    for sx in (-1, 1):
        for sy in (-1, 1): g.append(box("post", (sx * w, sy * w, B), (sx * (w - .010), sy * (w - .010), T + .002), K, .0015))
    for a in range(4): g += [spin(box("bar", (-w, -w - .002, zz), (w, -w + .004, zz + .006), K, .001), 90 * a) for zz in (B + .07, B + .145)]; spin(pane(f"glass-{a}", [(-w + .008, -w + .005, B), (w - .008, -w + .005, B), (w - .008, -w + .005, T), (-w + .008, -w + .005, T)]), 90 * a)
    g += L.socket((0, 0, -.300), (0, 0, -1), K, False); g.append(rod("stem", [(0, 0, T), (0, 0, -.262)], .006, K, 8)); fuse("lantern", g); L.bulb("bulb", (0, 0, -.302), (0, 0, -1), .85)


def recliner():
    """Wide recliner in taupe suede cloth: three rolls at the back, thick arms, closed foot rest."""
    C = "fabric-suede-taupe"; nz = lambda p, s=6, a=.004, q=0: a * noise.noise(Vector((p.x * s, p.y * s, p.z * s + q))); g = []; b = lambda *a, **k: g.append(soft.block("c", *a, **k)); W = .92; w = W / 2
    b((-w + .02, -.36, .05), (w - .02, .30, .33), .03, C, .06, lambda p: p + Vector((nz(p), nz(p, q=3), 0)))
    for s in (-1, 1):
        lo, hi = sorted((s * w, s * (w - .175))); m = (lo + hi) / 2
        b((lo, -.42, .05), (hi, .28, .60), .055, C, .045, lambda p: p + Vector(((p.x - m) * .10 * math.sin(max(0, p.z - .3) * 5.5) + nz(p, 7), nz(p, 7, .006, 2), (.020 * (1 - ((p.x - m) / .09) ** 2) + .012 * math.cos(p.y * 7) - .02 * max(0, (p.y - .1) / .2) if p.z > .5 else 0) + nz(p, 9, .005, 5) * (p.z > .1))))
    b((-.280, -.44, .30), (.280, .16, .475), .06, C, .035, lambda p: p + Vector((0, nz(p), (.022 * (1 - (p.x / .29) ** 2) - .020 * math.exp(-((p.y + .10) / .17) ** 2) if p.z > .4 else 0) + nz(p, 8, .007, 4))))
    b((-.280, -.455, .075), (.280, -.375, .325), .035, C, .045, lambda p: p + Vector((0, nz(p, 6, .006) - .014 * (1 - (p.x / .28) ** 2) * (p.y < -.4), 0)))
    a = math.radians(17); base = Vector((0, .135, .40)); up, back = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))
    for k, (z0, z1, t, hw) in enumerate(((0, .235, .16, .31), (.215, .435, .19, .325), (.415, .655, .215, .335))):
        def warp(p, k=k, z0=z0, z1=z1, hw=hw, t=t): x, y, z = p; f = (1 - abs(x / hw) ** 4); e = 1 - ((z - (z0 + z1) / 2) / ((z1 - z0) / 2)) ** 2; y -= .030 * f * e * (y < 0) ; y += nz(p, 6, .009, k) + .006 * math.sin(x * 23 + k) * e * (y < 0); return base + Vector((x, 0, 0)) + up * (z - .012 * (1 - f) * (k == 2)) + back * y
        b((-hw, -t / 2, z0), (hw, t / 2, z1), .055, C, .032, warp)
    b((-.33, .17, .10), (.33, .25, .62), .03, C, .07, lambda p: p + Vector((0, (p.z - .3) * .26, 0)))
    g += [box("foot", (sx * .36 - .03, sy - .03, 0), (sx * .36 + .03, sy + .03, .055), "plastic-black-matte", .004) for sx in (-1, 1) for sy in (-.33, .22)]
    for o in g[:-4]: world_uv(o)
    o = fuse("recliner", g); ys = [v.co.y for v in o.data.vertices]; shift(o, (0, -(min(ys) + max(ys)) / 2, 0))


def ottoman():
    """A long tufted ottoman in gray cream linen on black feet."""
    HX, HY, Z0, Z1, C = .56, .34, .12, .44, "fabric-linen-cream"; bx, by = [-.42 + .14 * i for i in range(7)], [-.21, -.07, .07, .21]; pts = [(x, y) for x in bx for y in by] + [(x + .07, y + .07) for x in bx[:-1] for y in by[:-1]]
    def warp(p):
        if p.z < Z1 - .06: return p + Vector((.006 * math.copysign(1, p.x) * math.sin((p.z - Z0) * 9) if abs(p.x) > HX - .05 else 0, .006 * math.copysign(1, p.y) * math.sin((p.z - Z0) * 9) if abs(p.y) > HY - .05 else 0, 0))
        d = min(math.hypot(p.x - a, p.y - b) for a, b in pts); u, v = (p.x + p.y) / .14, (p.x - p.y) / .14; crease = max(math.exp(-((u - round(u)) / .10) ** 2), math.exp(-((v - round(v)) / .10) ** 2)) if abs(p.x) < .47 and abs(p.y) < .26 else 0
        return p + Vector((0, 0, .022 - .034 * math.exp(-(d / .022) ** 1.5) - .007 * crease - .02 * max(0, abs(p.x) / HX - .8) * 2 - .02 * max(0, abs(p.y) / HY - .7) * 1.6))
    o = soft.block("top", (-HX, -HY, Z0), (HX, HY, Z1), .035, C, .0175, warp, skip=("-z",)); world_uv(o); soft.reduce(o, 9000); g = [o]
    for x, y in pts: b = lathe("button", [(.011, -.002), (.0105, .002), (.006, .0045), (0, .005)], C, segments=10); smooth(b, 60); world_uv(b); g.append(shift(b, (x, y, warp(Vector((x, y, Z1))).z + .001)))
    g += [box("under", (-HX + .02, -HY + .02, Z0 - .004), (HX - .02, HY - .02, Z0 + .004), "plastic-black-matte", 0)] + [shift(turned("leg", [(0, 0), (.018, 0), (.020, .004), (.034, .075), (.030, .085), (.034, .095), (.034, .118), (0, .118)], "wood-ebony", 20), (sx * (HX - .07), sy * (HY - .07), 0)) for sx in (-1, 1) for sy in (-1, 1)]; fuse("ottoman", g)


def rug(W=2.3, D=1.6, mat="rug-scroll-red"):
    n, m = 40, 28; bm = bmesh.new(); u = bm.loops.layers.uv.new("UVMap"); X = [-W / 2, -W / 2 + .004, *[-W / 2 + .03 + (W - .06) * i / n for i in range(n + 1)], W / 2 - .004, W / 2]; Y = [-D / 2, -D / 2 + .004, *[-D / 2 + .03 + (D - .06) * i / m for i in range(m + 1)], D / 2 - .004, D / 2]; z = lambda x, y: .0004 if abs(x) > W / 2 - 1e-6 or abs(y) > D / 2 - 1e-6 else .0085 + .0008 * noise.noise(Vector((x * 5, y * 5, 1)))
    V = [[bm.verts.new((x, y, z(x, y))) for x in X] for y in Y]
    for a, b in zip(V, V[1:]):
        for i in range(len(X) - 1):
            f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            for l in f.loops: c = l.vert.co; l[u].uv = (c.x / W + .5, c.y / D + .5)
    o = finish("rug", bm, mat, "shell", 60, hard=False, fix=False)


def throw_over(path, w, mat, seed=1, n=34, thick=.008):
    """A blanket over a sofa back. path: (y, z) points from the front hem, over the top, to the rear hem."""
    line = bend([(0, y, z) for y, z in path], 8); k = len(line); nz = lambda *p: noise.noise(Vector(p)); rows = []
    for i, p in enumerate(line):
        t = i / (k - 1); d = (line[min(i + 1, k - 1)] - line[max(i - 1, 0)]).normalized(); out = Vector((0, -d.z, d.y)) if True else 0; free = min(1, abs(t - .5) * 2.2); row = []
        for j in range(n + 1): x = -w / 2 + w * j / n; q = .007 * free * nz(x * 9 + seed, t * 2, 3) + .006 * free * nz(x * 19, t * 3, seed) + .0025; row.append(p + out * (q + .004) + Vector((x + .012 * nz(t * 4, seed, 1) * free, 0, .010 * nz(x * 4, seed, 8) * (1 if i in (0, k - 1) else 0))))
        rows.append(row)
    s = [0]
    for a, b in zip(line, line[1:]): s.append(s[-1] + (b - a).length)
    return sheet("throw", rows, mat, -thick, uv=[[(w * j / n, v) for j in range(n + 1)] for v in s])


def welcome():
    g = [board("plank", (-.21, -.018, -.075), (.21, 0, .075), "paint-5c5752", "x", .003, 3)]; me = bpy.data.meshes.new("print"); me.from_pydata([(-.195, -.0184, -.046), (.195, -.0184, -.046), (.195, -.0184, .046), (-.195, -.0184, .046)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UVMap")
    for l, c in zip(u.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = c
    g.append(add("print", me, "art-rec-room-welcome")); fuse("sign", g)


def inn_sign(art, w, h, body, trim, W, H):
    """A small painted tavern sign: a board with a curved crest and foot, the picture in a molding."""
    crest = [(-W / 2, -H / 2 + .03), (-W / 2 + .03, -H / 2 + .008), (-.03, -H / 2 + .012), (0, -H / 2), (.03, -H / 2 + .012), (W / 2 - .03, -H / 2 + .008), (W / 2, -H / 2 + .03), (W / 2, H / 2 - .045), (W / 2 - .02, H / 2 - .030), (.05, H / 2 - .022), (.02, H / 2), (-.02, H / 2), (-.05, H / 2 - .022), (-W / 2 + .02, H / 2 - .030), (-W / 2, H / 2 - .045)]
    g = [extrude("board", crest, .014, body, "y", -.014, .002)]; import importlib.util; s = importlib.util.spec_from_file_location("artkit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit); t = .014
    r = kit.ring("trim", (-w / 2 - t, -h / 2 - t, w / 2 + t, h / 2 + t), [(0, .013), (0, .026, .003), (t, .024, .003), (t, .016)], trim, seed=art); p = kit.picture("picture", w, h, .0165, f"art-{art}"); fuse("sign", g + [r, p])


def other(aid, **consts):
    """The build.py of another asset as a module, with some of its constants changed."""
    import importlib.util; s = importlib.util.spec_from_file_location("other", ROOT / f"assets/{aid}/build.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    for k, v in consts.items(): setattr(m, k, v)
    return m


def sofa(which):
    """The two tan sofas share their shape with sofas of this project."""
    if which == "loveseat":
        other("sofa-gray-2cushion", CLOTH="fabric-chenille-tan", WOOD=DARKWOOD).build()
        for o in bpy.data.objects:
            if o.type == "MESH": o.data.transform(Matrix.Diagonal((.857, 1, 1, 1))); o.data.update()
    else: other("sofa-charcoal-3seat", CLOTH="fabric-chenille-tan").build()


def throw(which, x, w, mat, down, seed):
    """A blanket over the back of one of the sofas: rays from inside the back find its surface. Prints where it goes in the sofa's own axes."""
    from mathutils.bvhtree import BVHTree
    ready = ROOT / f"build/assets/rec-room-{'loveseat' if which == 'loveseat' else 'sofa-tan'}/asset.blend"          # the built sofa when there is one, it takes a minute to make
    if ready.exists():
        with bpy.data.libraries.load(str(ready)) as (src, dst): dst.objects = src.objects
        for o in dst.objects: bpy.context.scene.collection.objects.link(o)
    else: sofa(which)
    V, F = [], []
    for o in [o for o in bpy.data.objects if o.type == "MESH"]: k = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [[k + i for i in p.vertices] for p in o.data.polygons]; bpy.data.objects.remove(o)
    T = BVHTree.FromPolygons(V, F); n, m = 36, 44; nz = lambda *p: noise.noise(Vector(p)); P = []; c = Vector((0, .34, .62)); a0, a1 = math.radians(down[0]), math.radians(down[1])
    for i in range(m + 1):
        t = i / m; row = []
        for j in range(n + 1):
            X = x - w / 2 + w * j / n + .010 * nz(t * 4, seed, 1); ta = a0 + (a1 - a0) * (t + .02 * nz(j / n * 4, seed, 8) * (abs(t - .5) * 2)); d = Vector((0, -math.sin(ta), math.cos(ta))); q = Vector((X, c.y, c.z)) + d * 1.2; hit = T.ray_cast(q, -d)[0]
            r = (Vector(hit) - Vector((X, c.y, c.z))).dot(d) if hit else .2; row.append((X, ta, r))
        P.append(row)
    P = [[(P[i][j][0], P[i][j][1], max(P[max(0, min(m, i + a))][max(0, min(n, j + b))][2] for a in (-1, 0, 1) for b in (-1, 0, 1))) for j in range(n + 1)] for i in range(m + 1)]
    for _ in range(3): P = [[(P[i][j][0], P[i][j][1], max(P[i][j][2], sum(P[max(0, min(m, i + a))][max(0, min(n, j + b))][2] for a in (-1, 0, 1) for b in (-2, -1, 0, 1, 2)) / 15)) for j in range(n + 1)] for i in range(m + 1)]
    rows = []
    for i, row in enumerate(P): t = i / m; f = abs(t - .5) * 2; rows.append([Vector((X, c.y - math.sin(a) * (r + .013 + f * .010 * abs(nz(X * 8 + seed, t * 2, 3)) + f * .005 * nz(X * 19, t * 3, seed)), c.z + math.cos(a) * (r + .013 + f * .010 * abs(nz(X * 8 + seed, t * 2, 3))))) for X, a, r in row])
    run = [0]
    for a, b in zip(rows, rows[1:]): run.append(run[-1] + (b[n // 2] - a[n // 2]).length)
    o = sheet("throw", rows, mat, .008, uv=[[(w * j / n, v) for j in range(n + 1)] for v in run]); co = [v.co for v in o.data.vertices]; lo = [min(q[k] for q in co) for k in range(3)]; hi = [max(q[k] for q in co) for k in range(3)]; at = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]); shift(o, [-v for v in at]); print("AT", [round(v, 4) for v in at])


def clock():
    """A round pewter clock, 28 cm, with the works of the black one."""
    other("wall-clock-black").build()
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        o.data.transform(Matrix.Diagonal((.74, .8, .74, 1))); o.data.update()
        for i, m in enumerate(o.data.materials):
            if m and m.name.startswith("enamel-black-cabinet"): o.data.materials[i] = material("metal-pewter-brushed")


def tv():
    """A 55 inch TV with a bowed silver bar below the picture."""
    other("tv-55in").build(); up = .055
    for o in bpy.data.objects:
        if o.type == "MESH": shift(o, (0, 0, up))
    n = 24; pts = [(-.612 + 1.224 * i / n, -.044 - .016 * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]; b = slab("bar", pts + [(.612, -.006), (-.612, -.006)], .0, up - .002, "metal-aluminum-satin", .004); b.name = "tv-bar"
