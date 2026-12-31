"""Everything special to the foyer, the stairs, the upper hall, and the study. One function per asset, called by assets/<id>/build.py.
Origins sit at floor center, wall pieces at the middle of their back. The front faces -Y."""
import importlib.util, math, random
from bl.common import *
import shapes as S
from shapes import board, rod, turned, smooth_line, fuse, extrude, ribbon, place, slab, rounded, bar, copy
import lampkit
import potted
from potted import Green, pot, saucer, soil, UP, GOLD, STRAP, LANCE, OVAL

NI, BLACK = "metal-nickel-brushed", "paint-black-wood"


def _load(path):
    spec = importlib.util.spec_from_file_location("part_" + str(abs(hash(path))), ROOT / path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def art(kind, name, size, **kw):
    k = _load("assets/art-kit/kit.py"); return k.canvas(name, size, **kw) if kind == "canvas" else k.framed(name, size, **kw)


def around(n, r, start=0.0): return [(r * math.cos(start + 2 * math.pi * k / n), r * math.sin(start + 2 * math.pi * k / n)) for k in range(n)]


# ------------------------------------------------------------------ lamps

def chandelier():
    """Six arms rise from a low hub to frosted bells that open upward. Thin straps sweep from a crown on the chain down to the arms."""
    R, HUB, CUP, CROWN = 0.268, -1.462, -1.392, -1.035; m, glass, bulbs = [], [], []
    m.append(turned("canopy", [(0, -0.046), (0.006, -0.045), (0.009, -0.038), (0.030, -0.032), (0.052, -0.018), (0.064, -0.004), (0.065, 0)], NI, 40)); links = 32; top, low = -0.050, CROWN - 0.0
    for i in range(links):                                     # chain, every other link turned
        z = top + (low + 0.028 - top) * (i + 0.5) / links; h, w = 0.0185, 0.0085; pts = [(w * math.cos(a), h * math.sin(a)) for a in (2 * math.pi * k / 10 for k in range(10))]
        m.append(rod("link", [(x, 0, z + y) if i % 2 else (0, x, z + y) for x, y in pts], 0.0017, NI, 5, closed=True))
    m.append(rod("cord", [(0.002 * math.cos(z * 25), 0.002 * math.sin(z * 25), z) for z in (top + (low - top) * k / 30 for k in range(31))], 0.0014, "plastic-silver-gray", 5))
    m.append(turned("crown", [(0, CROWN - 0.045), (0.006, CROWN - 0.045), (0.010, CROWN - 0.040), (0.026, CROWN - 0.034), (0.030, CROWN - 0.026), (0.030, CROWN - 0.010), (0.024, CROWN - 0.004), (0.012, CROWN + 0.004), (0.006, CROWN + 0.016), (0, CROWN + 0.018)], NI, 32))
    m.append(rod("column", [(0, 0, CROWN - 0.04), (0, 0, HUB + 0.03)], 0.0055, NI, 14))
    m.append(turned("hub", [(0, HUB - 0.073), (0.007, HUB - 0.071), (0.0115, HUB - 0.062), (0.0095, HUB - 0.052), (0.005, HUB - 0.046), (0.006, HUB - 0.042), (0.020, HUB - 0.036), (0.036, HUB - 0.022), (0.044, HUB - 0.004), (0.045, HUB + 0.010), (0.038, HUB + 0.020), (0.018, HUB + 0.030), (0.010, HUB + 0.046), (0, HUB + 0.048)], NI, 40))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.2; o = Vector((math.cos(a), math.sin(a), 0)); at = lambda r, z: o * r + Vector((0, 0, z))
        m.append(rod("arm", [at(*p) for p in smooth_line([(0.036, HUB), (0.085, HUB - 0.024), (0.150, HUB - 0.028), (0.215, HUB - 0.004), (0.255, HUB + 0.032), (R, CUP)], 20)], 0.0062, NI, 10))
        m.append(rod("strap", [at(*p) for p in smooth_line([(0.026, CROWN - 0.020), (0.052, CROWN - 0.050), (0.070, CROWN - 0.125), (0.066, CROWN - 0.215), (0.078, CROWN - 0.300), (0.125, CROWN - 0.365), (0.185, CROWN - 0.405), (0.222, HUB + 0.004)], 26)], 0.0036, NI, 7))
        m.append(place(turned("cup", [(0, CUP - 0.012), (0.006, CUP - 0.011), (0.009, CUP - 0.004), (0.020, CUP), (0.028, CUP + 0.010), (0.031, CUP + 0.024), (0.029, CUP + 0.025), (0.018, CUP + 0.008), (0, CUP + 0.006)], NI, 26), at(R, 0)))
        out = smooth_line([(0.024, CUP + 0.010), (0.034, CUP + 0.030), (0.040, CUP + 0.055), (0.047, CUP + 0.078), (0.062, CUP + 0.098)], 10); prof = out + [(0.0612, CUP + 0.1002)] + [(r - 0.0030, z + 0.0012) for r, z in out[::-1]] + [out[0]]
        glass.append(place(turned("shade", prof, "glass-frosted-white", 34, angle=60), at(R, 0)))
        m.append(place(lathe("socket", [(0.013, CUP + 0.006), (0.013, CUP + 0.030), (0, CUP + 0.030)], "plastic-white", segments=14), at(R, 0))); b, c = lampkit.bulb("bulb", at(R, CUP + 0.030), size=0.70, segments=14); bulbs.append(b); m.append(c)
    fuse("frame", m); fuse("shades", glass); o = fuse("bulbs", bulbs); o["role"] = "light"


def mushroom():
    """Ceiling light: a white ring and a frosted bowl like the head of a mushroom, with a nickel knob."""
    ring = turned("ring", [(0.060, 0), (0.092, 0), (0.095, -0.004), (0.094, -0.024), (0.088, -0.030), (0.060, -0.030)], "enamel-white-warm", 44)
    out = smooth_line([(0.078, -0.028), (0.080, -0.044), (0.105, -0.058), (0.134, -0.078), (0.139, -0.100), (0.122, -0.126), (0.080, -0.146), (0.030, -0.155), (0.001, -0.156)], 26)
    bowl = turned("bowl", out + [(max(r - 0.0032, 0.0008), z + 0.0030) for r, z in out[::-1]], "glass-frosted-white", 52, angle=70)
    knob = turned("knob", [(0, -0.172), (0.005, -0.171), (0.008, -0.165), (0.006, -0.159), (0.010, -0.155), (0, -0.154)], NI, 20)
    b1, s1 = lampkit.bulb("bulb-1", (0.030, 0, -0.050), (0.9, 0, -0.6), 0.75); b2, s2 = lampkit.bulb("bulb-2", (-0.030, 0, -0.050), (-0.9, 0, -0.6), 0.75)
    plate = turned("plate", [(0, -0.026), (0.058, -0.026), (0.061, -0.022), (0.061, 0), (0, 0)], "metal-aluminum-satin", 30); fuse("fitting", [ring, knob, plate, s1, s2]); bowl.name = "bowl"; o = fuse("bulbs", [b1, b2]); o["role"] = "light"


def torchiere():
    """A thin black pole with a round, flat LED head that shines at the ceiling."""
    p = [turned("base", [(0, 0), (0.122, 0), (0.127, 0.003), (0.127, 0.018), (0.122, 0.023), (0.020, 0.025), (0.0135, 0.030), (0.0135, 0.050), (0, 0.050)], "metal-black-powder", 48)]
    p.append(turned("pole", [(0.0105, 0.045)] + [q for z in (0.62, 1.20) for q in ((0.0105, z), (0.0118, z + 0.003), (0.0118, z + 0.009), (0.0105, z + 0.012))] + [(0.0105, 1.715), (0, 1.715)], "metal-black-powder", 18))
    ax = Vector((0, -0.12, 1)).normalized(); at = Vector((0, 0, 1.705)); p.append(place(turned("head", [(0, 0), (0.030, 0), (0.034, 0.012), (0.118, 0.020), (0.126, 0.025), (0.128, 0.040), (0.124, 0.044), (0.109, 0.044), (0.107, 0.040), (0, 0.040)], "plastic-black-matte", 56), at, ax))
    led = place(turned("bulb", [(0, 0.0415), (0.1068, 0.0415), (0.1068, 0.0402), (0, 0.0402)], "bulb-warm", 48, role="light"), at, ax); led["role"] = "light"; fuse("stand", p)


def library_lamp():
    """Brass lamp with a long trough shade on a stem, as on a reading desk."""
    B = "metal-brass-satin"; p = [turned("base", [(0, 0), (0.078, 0), (0.082, 0.004), (0.080, 0.012), (0.060, 0.018), (0.020, 0.023), (0.012, 0.030), (0.009, 0.040), (0, 0.040)], B, 44), rod("stem", [(0, 0, 0.035), (0, 0, 0.30), (0, -0.004, 0.318), (0, -0.018, 0.330), (0, -0.045, 0.335)], 0.0062, B, 14), turned("knuckle", [(0, 0.190), (0.009, 0.190), (0.012, 0.196), (0.012, 0.206), (0.009, 0.212), (0, 0.212)], B, 20)]
    arc = [(0.047 * math.cos(math.radians(a)), 0.047 * math.sin(math.radians(a))) for a in range(-14, 195, 11)]; ring = arc + [(x * 0.955, y * 0.955) for x, y in arc[::-1]]; L = 0.150
    p.append(place(S.loft("shade", [[(x, y - 0.058, z + 0.285) for y, z in ring] for x in (-L, L)], B, angle=40)))
    for s in (-1, 1): p.append(place(extrude("cap", arc, 0.002, B, "x", s * L - 0.001), (0, -0.058, 0.285)))
    p.append(rod("socket", [(-L, -0.058, 0.300), (-0.075, -0.058, 0.300)], 0.012, "plastic-black-matte", 14)); b = rod("bulb", [(-0.075, -0.058, 0.300), (-0.070, -0.058, 0.300), (0.110, -0.058, 0.300), (0.116, -0.058, 0.300)], [0.010, 0.0125, 0.0125, 0.006], "bulb-warm", 16, role="light"); b["role"] = "light"
    p.append(rod("chain", [(0.07, -0.085, 0.262), (0.07, -0.085, 0.205)], 0.0011, B, 5)); fuse("lamp", p)


def study_fan():
    """Five pale oak blades with a pointed, curved tip under a white drum. No light. Everything that turns is `spin`."""
    W, BL = "enamel-white-warm", "study-wood-greige"; f = [turned("drum", [(0.075, 0), (0.078, -0.004), (0.078, -0.022), (0.104, -0.034), (0.124, -0.050), (0.128, -0.064), (0.128, -0.108), (0.122, -0.120), (0.096, -0.128), (0.030, -0.128)], W, 52)]
    for x, y in around(28, 0.110): a = math.atan2(y, x); q = box("vent", (-0.0026, -0.010, -0.0006), (0.0026, 0.010, 0.0012), "rubber-black", 0); q.data.transform(Matrix.Translation((x, y, -0.1238)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Rotation(-0.30, 4, "X")); f.append(q)
    f.append(turned("box", [(0.030, -0.150), (0.046, -0.152), (0.050, -0.160), (0.050, -0.196), (0.044, -0.208), (0.020, -0.215), (0, -0.216)], W, 40)); f += [rod("chain", [(0.034, 0, -0.200), (0.036, 0, -0.225), (0.036, 0, -0.395)], 0.0011, NI, 5), turned("bell", [(0, -0.436), (0.0052, -0.436), (0.0056, -0.430), (0.0040, -0.410), (0.0018, -0.396), (0, -0.395)], NI, 14)]; f[-1].data.transform(Matrix.Translation((0.036, 0, 0))); fuse("fan-fixed", f); lathe("bulb", [(0, -0.182), (0.002, -0.180), (0, -0.178)], "bulb-warm", segments=6, role="light")      # out of sight in its box: the switch knows a fan by its light
    s = [turned("hub", [(0.028, -0.129), (0.082, -0.130), (0.084, -0.134), (0.084, -0.144), (0.080, -0.149), (0.028, -0.150)], W, 44)]
    for k in range(5):
        M = Matrix.Rotation(2 * math.pi * k / 5 + 0.3, 4, "Z") @ Matrix.Translation((0, 0, -0.142)) @ Matrix.Rotation(math.radians(-12), 4, "X"); e = 0.505
        half = [(0.170, 0.030), (0.176, 0.046), (0.200, 0.052), (0.300, 0.058), (0.420, 0.064), (e - 0.018, 0.067), (e, 0.063), (e + 0.004, 0.052), (e + 0.003, 0.036), (e + 0.008, 0.022), (e + 0.018, 0.010), (e + 0.030, 0.0)]
        b = extrude("blade", [(x, -y) for x, y in half] + [(x, y) for x, y in half[-2::-1]], 0.0062, BL, "z", 0, 0.0010, role="dynamic", segments=1); S.grain(b, "x", k); parts = [b]
        for y in (-1, 1): parts.append(bar("iron", [(0.074, y * 0.012, 0.002), (0.100, y * 0.030, -0.006), (0.135, y * 0.040, -0.009), (0.170, y * 0.034, -0.005), (0.205, y * 0.012, -0.003)], 0.013, 0.006, W, across=(0, 1, 0), r=0.002, corner=1, role="dynamic"))
        parts.append(extrude("foot", [(0.185, -0.036), (0.235, -0.014), (0.240, 0.0), (0.235, 0.014), (0.185, 0.036)], 0.004, W, "z", -0.0045, 0.001, role="dynamic", segments=1))
        for q in parts: q.data.transform(M); s.append(q)
    fuse("spin", s)


# ------------------------------------------------------------------ foyer and hall

def console():
    """Black console table: a glass top, square legs, a glass shelf low down."""
    p = []; X, Y = 0.535, 0.185
    for x in (-X, X):
        for y in (-Y, Y): p.append(board("leg", (x - 0.015, y - 0.015, 0), (x + 0.015, y + 0.015, 0.748), "metal-black-powder", "z", 0.002))
    for z in (0.715, 0.165):
        for y in (-Y, Y): p.append(board("rail", (-X, y - 0.010, z), (X, y + 0.010, z + 0.030), "metal-black-powder", "x", 0.0015))
        for x in (-X, X): p.append(board("rail", (x - 0.010, -Y, z), (x + 0.010, Y, z + 0.030), "metal-black-powder", "y", 0.0015))
    p.append(slab("top", rounded([(-0.55, -0.20), (0.55, -0.20), (0.55, 0.20), (-0.55, 0.20)], 0.008, 3), 0.748, 0.760, "lacquer-black-gloss", 0.002)); p.append(slab("shelf", rounded([(-0.518, -0.168), (0.518, -0.168), (0.518, 0.168), (-0.518, 0.168)], 0.003, 2), 0.1955, 0.2035, "lacquer-black-gloss", 0.0015)); fuse("console", p)


def bench():
    """Low dark bench on two board legs with a notch."""
    M = "wood-oak-umber"; p = [board("seat", (-0.475, -0.125, 0.402), (0.475, 0.125, 0.430), M, "x", 0.004, 1)]
    for s in (-1, 1): q = extrude("leg", [(-0.110, 0), (-0.055, 0), (-0.030, 0.050), (0, 0.064), (0.030, 0.050), (0.055, 0), (0.110, 0), (0.110, 0.403), (-0.110, 0.403)], 0.024, M, "x", s * 0.385 - 0.012, 0.002, segments=1); p.append(S.grain(q, "z", s + 4))
    p += [board("apron", (-0.375, y - 0.010, 0.335), (0.375, y + 0.010, 0.403), M, "x", 0.002, 7 + i) for i, y in enumerate((-0.085, 0.085))]; fuse("bench", p)


def plates():
    """Seven small plates with a dark rim, staggered down a wire: mint, white, and blue-gray glazes."""
    p = [rod("wire", [(0, -0.004, 0.375), (0, -0.004, -0.36)], 0.0022, "iron-black-satin", 6)]; g = ["glaze-sage-green", "ceramic-white-satin", "glaze-blue-gray", "ceramic-matte-sage", "glaze-sage-green", "ceramic-white-satin", "glaze-olive-green"]
    for i, m in enumerate(g):
        z = 0.330 - 0.110 * i; x = 0.034 * (-1) ** i; r = 0.0590; at, d = (x, -0.008, z), (0, -1, 0)
        p.append(place(turned("rim", [(r - 0.007, 0.0100), (r - 0.002, 0.0145), (r + 0.001, 0.0135), (r, 0.0110), (r - 0.012, 0.002), (0, 0), ], "iron-black-satin", 34, role="shell"), at, d)); p.append(place(turned("glaze", [(0, 0.0040), (0.030, 0.0045), (0.046, 0.0085), (r - 0.0065, 0.0120), (r - 0.0065, 0.0095)], m, 34, role="shell"), at, d))
        p.append(rod("arm", [(0, -0.004, z), (x, -0.007, z)], 0.0020, "iron-black-satin", 6))
    fuse("plates", p)


def chime():
    """Plain cream cover of the door bell's chime."""
    C = "plastic-doorbell-cream"; p = [box("back", (-0.062, -0.012, -0.097), (0.062, 0, 0.097), C, 0.002), box("cover", (-0.065, -0.050, -0.100), (0.065, -0.008, 0.100), C, 0.006)]
    p += [box("slot", (-0.0655, -0.040 + 0.008 * i, -0.055), (0.0655, -0.037 + 0.008 * i, 0.055), "plastic-taupe", 0) for i in range(3)]; fuse("chime", p)


def trunks():
    """Two boxes of pale wood with dark bands, the small one on the large one."""
    p = []
    for w, d, z0, h, turn, seed in ((0.36, 0.26, 0.0, 0.150, 0, 1), (0.28, 0.20, 0.150, 0.130, 5, 5)):
        x, y, q = w / 2, d / 2, []; lid = z0 + h * 0.70
        q.append(board("body", (-x + 0.004, -y + 0.004, z0), (x - 0.004, y - 0.004, lid), "wood-tan-natural", "x", 0.002, seed)); q.append(board("lid", (-x + 0.002, -y + 0.002, lid + 0.003), (x - 0.002, y - 0.002, z0 + h), "wood-tan-natural", "x", 0.006, seed + 1)); q.append(board("gap", (-x + 0.008, -y + 0.008, lid - 0.002), (x - 0.008, y - 0.008, lid + 0.005), "wood-antique-dark", "x", 0))
        for a in (-x * 0.62, 0, x * 0.62):
            for s in (-1, 1): q.append(board("band", (a - 0.011, s * (y - 0.002) - 0.003, z0 + 0.002), (a + 0.011, s * (y - 0.002) + 0.003, z0 + h - 0.006), "wood-antique-dark", "z", 0.001, 3)); 
        for sx in (-1, 1):
            for sy in (-1, 1): q.append(board("post", (sx * (x - 0.009) - 0.010, sy * (y - 0.009) - 0.010, z0), (sx * (x - 0.009) + 0.010, sy * (y - 0.009) + 0.010, z0 + h - 0.004), "wood-antique-dark", "z", 0.002, 4))
        q.append(box("latch", (-0.012, -y - 0.006, lid - 0.018), (0.012, -y, lid + 0.014), "metal-brass-antique", 0.0015)); o = fuse("box", q); o.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z")); p.append(o)
    fuse("trunks", p)


def vase_grass():
    """Tall faceted white vase with dry grasses."""
    prof = [(0.0, 0.0), (0.040, 0.0), (0.050, 0.030), (0.057, 0.075), (0.045, 0.135), (0.026, 0.185), (0.024, 0.215), (0.031, 0.235)]; o = lathe("vase", prof + [(r - 0.004, z) for r, z in prof[::-1][:-2]], "ceramic-white", segments=9); harden(o, 12); world_uv(o)
    r = random.Random(4); B, C = Green(), Green()
    for i in range(34):
        a = i * GOLD; t = math.sqrt((i + 0.5) / 34); o = Vector((math.cos(a), math.sin(a), 0)); H = r.uniform(0.44, 0.60); foot = o * 0.012 * t + UP * 0.16; tip = o * 0.155 * t * r.uniform(0.8, 1.1) + UP * H; mid = foot.lerp(tip, 0.55) - o * 0.025 * t + UP * 0.01; end, d = C.stalk([foot, mid, tip], 0.0013, 0.0008, 4, 7)
        for k in range(9): q = Vector(end) - d * (0.011 * k); w = a + k * 2.4; s = Vector((math.cos(w), math.sin(w), 0)); B.leaf(q, d + s * 0.55, s, r.uniform(0.020, 0.034), 0.0052, LANCE, r.randrange(999), nx=1, ny=3, fold=0.3, droop=0.5, thick=0.0008)
        if i % 3 == 0: B.leaf(foot.lerp(mid, 0.6), o + UP * 1.6, o - UP * 0.2, 0.26, 0.006, STRAP, i, nx=1, ny=6, fold=0.3, droop=1.0)
    for n, G in (("heads", B), ("stems", C)):
        G.done(n, "leaf-grass-soft"); q = bpy.data.objects[n]
        q.data.materials[0] = material("paint-c9ab78"); q.data.uv_layers[0].name = "UVMap"


def heron():
    """A standing heron of dark bronze, neck stretched, on a small oval foot."""
    M = "metal-bronze-dark"; P = smooth_line([(0.085, 0, 0.235), (0.045, 0, 0.250), (0.0, 0, 0.268), (-0.038, 0, 0.292), (-0.052, 0, 0.330), (-0.040, 0, 0.368), (-0.046, 0, 0.402), (-0.066, 0, 0.420), (-0.090, 0, 0.421), (-0.150, 0, 0.412)], 40)
    def R(t): K = [(0, 0.003), (0.10, 0.016), (0.24, 0.033), (0.34, 0.032), (0.44, 0.017), (0.58, 0.0095), (0.70, 0.0090), (0.76, 0.0125), (0.82, 0.0105), (0.86, 0.0045), (1, 0.0010)]; i = next(i for i in range(len(K) - 1) if t <= K[i + 1][0] + 1e-9); (a, u), (b, v) = K[i], K[i + 1]; q = (t - a) / (b - a); q = q * q * (3 - 2 * q); return u + (v - u) * q
    o = rod("body", P, [R(i / (len(P) - 1)) for i in range(len(P))], M, 14)
    for v in o.data.vertices: v.co.y *= 0.72
    smooth(o, 80); p = [o, slab("foot", [(0.075 * math.cos(a) * 1.0, 0.050 * math.sin(a)) for a in (2 * math.pi * k / 28 for k in range(28))], 0, 0.012, M, 0.004)]
    p += [rod("leg", [(0.022 + dx, y, 0.010), (0.020 + dx, y, 0.120), (0.030, y * 0.7, 0.240)], [0.0040, 0.0036, 0.0065], M, 8) for y, dx in ((0.014, -0.012), (-0.014, 0.010))]; fuse("heron", p); o = bpy.data.objects["heron"]; o.data.transform(Matrix.Translation((0.030, 0, 0)))


def demilune():
    """Half-round table of dark cherry: the straight side at the wall, an apron, four slim tapered legs."""
    M = "wood-cherry-umber"; half = lambda r, y0, n=24: [(-r * math.cos(math.pi * k / n), y0 - r * math.sin(math.pi * k / n)) for k in range(n + 1)]; top = half(0.280, 0.140); p = [S.grain(slab("top", top[::1] + [], 0.678, 0.700, M, 0.005), "x", 2)]
    inner = half(0.250, 0.132); ring = inner + [(x * 0.92, 0.132 + (y - 0.132) * 0.92) for x, y in inner[::-1]]; p.append(S.grain(extrude("apron", ring, 0.075, M, "z", 0.603, 0, segments=1), "x", 3)); p.append(board("back", (-0.244, 0.116, 0.603), (0.244, 0.132, 0.678), M, "x", 0.001, 4))
    for a in (4, 62, 118, 176):
        x, y = -0.234 * math.cos(math.radians(a)), 0.126 - 0.234 * math.sin(math.radians(a)); y = min(y, 0.114); rings = [[(x + u, y + v, z) for u, v in S.rect(w, w, 0.003, 2)] for z, w in ((0, 0.017), (0.004, 0.019), (0.30, 0.025), (0.585, 0.032), (0.604, 0.034), (0.680, 0.034))]; p.append(S.loft("leg", rings, M, seed=a))
    fuse("table", p)


def law_books():
    """Six old books in tan and dark red cloth, without titles, one lying on top."""
    p = []; x = -0.130; r = random.Random(3); C = ["paint-b98f5c", "paint-7c2a22", "paint-b98f5c", "paint-b18552", "paint-7c2a22"]
    def book(w, d, h, m, lie=None):
        q = [box("cover", (0, 0, 0), (0.0032, d, h), m, 0.001), box("cover", (w - 0.0032, 0, 0), (w, d, h), m, 0.001), box("spine", (0.0008, -0.0035, 0), (w - 0.0008, 0.003, h), m, 0.0025), box("pages", (0.003, 0.002, 0.003), (w - 0.003, d - 0.004, h - 0.003), "paper-pages-old", 0)]
        for z in (0.16, 0.30, 0.72, 0.86): q.append(box("band", (0.0004, -0.0050, h * z), (w - 0.0004, -0.002, h * z + 0.0035), m, 0.001))
        for z in (0.24, 0.79): q.append(box("label", (0.002, -0.0042, h * z - 0.012), (w - 0.002, -0.002, h * z + 0.012), "paint-3c1a18" if m != "paint-7c2a22" else "paint-b98f5c", 0))
        o = fuse("book", q)
        if lie: o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
        return o
    for m in C: w = r.uniform(0.045, 0.052); b = book(w, r.uniform(0.150, 0.158), r.uniform(0.212, 0.226), m); b.data.transform(Matrix.Translation((x, -0.080 + r.uniform(0, 0.004), 0))); p.append(b); x += w + 0.0008
    fuse("books", p); o = bpy.data.objects["books"]; c = (min(v.co.x for v in o.data.vertices) + max(v.co.x for v in o.data.vertices)) / 2; o.data.transform(Matrix.Translation((-c, 0, 0)))


def linen_shelves():
    """Four white shelves on cleats in the linen closet."""
    W = "paint-trim-white"; p = []; X, Y = 0.318, 0.175
    for i, z in enumerate((0.42, 0.80, 1.18, 1.56)):
        p.append(board("shelf", (-X, -Y, z - 0.019), (X, Y, z), W, "x", 0.0015, i)); p.append(board("cleat", (-X, Y - 0.018, z - 0.060), (X, Y, z - 0.019), W, "x", 0.001, i)); p += [board("cleat", (s * X - 0.009 - 0.009 * s, -Y + 0.03, z - 0.060), (s * X + 0.009 - 0.009 * s, Y - 0.018, z - 0.019), W, "y", 0.001, i) for s in (-1, 1)]
    fuse("shelves", p)


# ------------------------------------------------------------------ study

def study_sofa():
    """The body of sofa-charcoal-3seat in gray velvet, with pale piping."""
    m = _load("assets/sofa-charcoal-3seat/build.py"); m.CLOTH = "study-velvet-gray"; old = m.soft.welt; m.soft.welt = lambda n, a, b, mat, **kw: old(n, a, b, "fabric-linen-gray", **kw); m.build()


def fire_console():
    """Electric fireplace: a raised middle with a dark firebox in weathered gray boards, and lower open shelves on both sides."""
    W, G = "study-wood-greige", "wood-gray-weathered"; p = []; D = 0.165; H, L = 0.93, 0.83; b = lambda n, lo, hi, a="x", s=0, m=W, v=0.002: p.append(board(n, lo, hi, m, a, v, s))
    b("top", (-0.395, -D - 0.012, H - 0.035), (0.395, D, H), "x", 1, v=0.004)
    for s in (-1, 1):
        a, o = sorted((s * 0.365, s * 0.385)); b("side", (a, -D, 0), (o, D, H - 0.035), "z", 2 + s); a, o = sorted((s * 0.632, s * 0.652)); b("end", (a, -D + 0.02, 0), (o, D, L - 0.028), "z", 5 + s); a, o = sorted((s * 0.385, s * 0.665)); b("wing", (a, -D + 0.008, L - 0.028), (o, D, L), "x", 7 + s, v=0.004)
        a, o = sorted((s * 0.385, s * 0.632)); b("back", (a, D - 0.010, 0.06), (o, D, L - 0.028), "z", 9 + s); b("post", (s * 0.622 - 0.022, -D + 0.008, 0), (s * 0.622 + 0.022, -D + 0.030, L - 0.028), "z", 11 + s)
        for z in (0.09, 0.34, 0.585): b("shelf", (a, -D + 0.026, z - 0.018), (o, D - 0.010, z), "x", int(z * 100) + s)
        b("foot", (a, -D + 0.020, 0), (o, -D + 0.036, 0.072), "x", 20 + s)
    b("shelf", (-0.365, -D + 0.006, 0.725), (0.365, D, 0.745), "x", 30); b("back", (-0.365, D - 0.010, 0.70), (0.365, D, H - 0.035), "x", 31); b("base", (-0.365, -D + 0.004, 0), (0.365, D - 0.1, 0.075), "x", 32)
    x0, z0, z1 = 0.255, 0.155, 0.605                         # gray front around the firebox
    for lo, hi in (((-0.365, 0.075), (-x0, 0.725)), ((x0, 0.075), (0.365, 0.725)), ((-x0, 0.075), (x0, z0)), ((-x0, z1), (x0, 0.725))): q = box("stone", (lo[0], -D + 0.010, lo[1]), (hi[0], -D + 0.050, hi[1]), G, 0); world_uv(q); p.append(q)
    q = "metal-black-powder"; p += [box("frame", (-x0, -D + 0.004, z0), (-x0 + 0.018, -D + 0.030, z1), q, 0.002), box("frame", (x0 - 0.018, -D + 0.004, z0), (x0, -D + 0.030, z1), q, 0.002), box("frame", (-x0, -D + 0.004, z0), (x0, -D + 0.030, z0 + 0.018), q, 0.002), box("frame", (-x0, -D + 0.004, z1 - 0.018), (x0, -D + 0.030, z1), q, 0.002)]
    p += [box("pane", (-x0 + 0.017, -D + 0.012, z0 + 0.017), (x0 - 0.017, -D + 0.016, z1 - 0.017), "screen-black-gloss", 0)]; fuse("console", p)


def bookcase():
    """Honey oak bookcase: three open shelves over two flat doors that open."""
    W, D, H, M = 0.90, 0.30, 1.95, "study-wood-honey"; X, Y = W / 2, D / 2; T = 0.020; p = []; b = lambda n, lo, hi, a="x", s=0, v=0.002: p.append(board(n, lo, hi, M, a, v, s))
    for s in (-1, 1): b("side", (s * X - (T if s > 0 else 0), -Y + 0.02, 0), (s * X + (T if s < 0 else 0), Y, H - 0.02), "z", 2 + s)
    b("top", (-X - 0.0, -Y + 0.004, H - 0.024), (X, Y, H), "x", 5, 0.004); b("back", (-X + T, Y - 0.008, 0.06), (X - T, Y - 0.001, H - 0.024), "z", 6); b("crown", (-X + T, -Y + 0.012, H - 0.074), (X - T, -Y + 0.030, H - 0.024), "x", 7); b("kick", (-X + T, -Y + 0.034, 0), (X - T, -Y + 0.050, 0.080), "x", 8)
    for i, z in enumerate((0.100, 0.660, 0.980, 1.300, 1.600)): b("shelf", (-X + T, -Y + 0.022, z - 0.020), (X - T, Y - 0.008, z), "x", 10 + i)
    b("inner", (-X + T, -Y + 0.060, 0.360), (X - T, Y - 0.008, 0.378), "x", 17)
    for s in (-1, 1): b("stile", (s * (X - 0.024) - 0.024, -Y + 0.004, 0), (s * (X - 0.024) + 0.024, -Y + 0.022, H - 0.024), "z", 20 + s)
    fuse("case", p); z0, z1, w = 0.108, 0.632, X - 0.050
    for s, n in ((-1, "door-left"), (1, "door-right")):
        hx = s * w; q = [S.grain(box("leaf", (min(0, -s * (w - 0.001)), 0, z0), (max(0, -s * (w - 0.001)), 0.018, z1), M, 0.002, role="dynamic"), "z", 30 + s), place(turned("knob", [(0, 0.026), (0.011, 0.025), (0.0155, 0.018), (0.012, 0.010), (0.007, 0.006), (0.007, -0.001), (0, -0.001)], "paint-3a2a20", 22), (-s * (w - 0.040), 0, z1 - 0.10), (0, -1, 0))]; world_uv(q[1]); o = fuse(n, q); o.location = (hx, -Y + 0.002, 0); o["role"] = "dynamic"


def study_desk():
    """Desk in two parts beside each other, dark tops on black frames with a foot in the shape of a T."""
    p = []; M = "metal-black-powder"
    for x0, x1, h, s in ((-0.095, 0.700, 0.740, 1), (-0.700, -0.105, 0.740, 2)):
        p.append(board("top", (x0, -0.300, h - 0.022), (x1, 0.300, h), "wood-black-brown-foil", "x", 0.002, s))
        for x in (x0 + 0.075, x1 - 0.075): p += [box("foot", (x - 0.025, -0.270, 0), (x + 0.025, 0.270, 0.026), M, 0.004), box("post", (x - 0.030, -0.010, 0.024), (x + 0.030, 0.050, 0.400), M, 0.003), box("post", (x - 0.024, -0.004, 0.395), (x + 0.024, 0.044, h - 0.040), M, 0.003), box("arm", (x - 0.022, -0.240, h - 0.044), (x + 0.022, 0.250, h - 0.022), M, 0.002)]
        p.append(box("beam", (x0 + 0.075, 0.005, h - 0.090), (x1 - 0.075, 0.035, h - 0.045), M, 0.002))
    fuse("desk", p)


def side_table():
    """Small black side table with a low shelf, for the plants."""
    p = [board("top", (-0.25, -0.20, 0.530), (0.25, 0.20, 0.550), "wood-black-brown-foil", "x", 0.002, 1), board("shelf", (-0.225, -0.175, 0.160), (0.225, 0.175, 0.176), "wood-black-brown-foil", "x", 0.002, 2)]
    for x in (-0.228, 0.228):
        for y in (-0.178, 0.178): p.append(box("leg", (x - 0.011, y - 0.011, 0), (x + 0.011, y + 0.011, 0.531), "metal-black-powder", 0.0015))
    fuse("table", p)


def copper_blind():
    """One of two wooden blinds beside each other in the study window: a rail behind a wooden valance, two-inch slats. It hangs raised."""
    from bl import covers
    W, M = 0.815, "study-wood-copper"; X = W / 2; p = [board("rail", (-X + 0.006, -0.016, 0.078), (X - 0.006, 0.0275, 0.1245), M, "x", 0.0015, 1), board("valance", (-X, -0.034, 0.066), (X, -0.027, 0.1300), M, "x", 0.0025, 2), board("bead", (-X, -0.0370, 0.118), (X, -0.031, 0.1300), M, "x", 0.002, 3)]; fuse("rails", p); old = covers.Two.done
    def done(self, name, mat, **kw):
        if name == "cords":                                  # the tapes of a narrow blind stand closer together
            for poses in self.v:
                for v in poses: v[:, 0] = v[:, 0] * 0.27 / 0.62
        return old(self, name, mat, **kw)
    covers.Two.done = done; covers.slats(W, 1.52, M, "fabric-canvas-tan"); covers.Two.done = old


def corner_chest():
    """Small cherry chest with two drawers' fronts and a flat top."""
    M = "wood-cherry-umber"; p = [board("top", (-0.225, -0.200, 0.530), (0.225, 0.200, 0.550), M, "x", 0.004, 1), board("body", (-0.210, -0.180, 0.060), (0.210, 0.190, 0.530), M, "z", 0.002, 2)]
    for x in (-0.195, 0.195):
        for y in (-0.165, 0.175): p.append(board("leg", (x - 0.015, y - 0.015, 0), (x + 0.015, y + 0.015, 0.062), M, "z", 0.002, 3))
    for z0, z1 in ((0.080, 0.285), (0.300, 0.510)): p.append(board("front", (-0.192, -0.190, z0), (0.192, -0.176, z1), M, "x", 0.003, int(z0 * 100))); p.append(place(turned("knob", [(0, 0.022), (0.010, 0.021), (0.013, 0.015), (0.007, 0.006), (0.007, -0.001), (0, -0.001)], "metal-brass-antique", 20), (0, -0.190, (z0 + z1) / 2), (0, -1, 0)))
    fuse("chest", p)


def bridge_frame():
    """Print of an old bridge in a light oak frame that leans on a console."""
    k = _load("assets/art-kit/kit.py"); before = set(bpy.data.objects); k.framed("study-bridge", (0.38, 0.29), 0.014, mat="wood-oak", depth=0.018, board="paint-efeee9", opening=(0.25, 0.165), glass=True); t = math.radians(-9)
    for o in set(bpy.data.objects) - before: o.data.transform(Matrix.Translation((0, -0.006, 0.0025)) @ Matrix.Rotation(t, 4, "X") @ Matrix.Translation((0, 0, 0.145)))
    q = box("leg", (-0.03, -0.001, 0.0), (0.03, 0.002, 0.20), "cardboard-gray", 0); q.data.transform(Matrix.Translation((0, 0.077, 0)) @ Matrix.Rotation(math.radians(14), 4, "X"))


def yucca():
    """Tall yucca: two thick bare canes, each with a head of long stiff leaves, in a green pot."""
    pot("ceramic-matte-sage", 0.100, 0.135, 0.230, lip=(0.030, 0.006)); saucer("ceramic-matte-sage", 0.140, 0.020); soil(0.205, 0.126, 3); B, C = Green(), Green()
    for k, (foot, top, n, L) in enumerate((((0.020, 0.010), (0.035, 0.015, 1.270), 38, 0.47), ((-0.040, -0.015), (-0.085, -0.030, 0.760), 24, 0.36))):
        a, b = Vector((*foot, 0.195)), Vector(top); P = [Vector(p) for p in smooth_line([a, a.lerp(b, 0.4) + Vector((0.012, 0, 0)), b], 12)]; C.stalk(P, 0.021 - 0.004 * k, 0.017 - 0.003 * k, 10, line=True); d = (P[-1] - P[-3]).normalized(); r = random.Random(7 + k)
        for i in range(n): t = i / (n - 1); w = i * GOLD; o = Vector((math.cos(w), math.sin(w), 0)); el = 0.05 + 1.35 * t; f = o * math.cos(el) + d * math.sin(el); B.leaf(b - d * (0.11 * (1 - t)) + o * 0.012, f, d * math.cos(el) - o * math.sin(el), L * r.uniform(0.85, 1.05) * (1 - 0.30 * t), 0.036, STRAP, r.randrange(999), nx=1, ny=8, fold=0.35, droop=1.15 - 0.75 * t + r.uniform(-0.15, 0.15), thick=0.0008, follow=True)
    B.done("leaves", "leaf-yucca-green"); C.done("canes", "cane-bamboo")


def spider_plant():
    """Large spider plant: a fountain of narrow leaves, and runners with young plants that hang over the front edge. Its foot is at 0, the runners hang below."""
    pot("ceramic-white", 0.075, 0.105, 0.165); soil(0.148, 0.098, 5); B, C = Green(), Green(); r = random.Random(11)
    def flat(v): v = Vector(v); return v
    for i in range(95): t = i / 94; w = i * GOLD; o = Vector((math.cos(w), math.sin(w), 0)); o.y = min(o.y, 0.45); el = 0.45 + 1.0 * t; f = o * math.cos(el) + UP * math.sin(el); B.leaf(o * 0.030 * (1 - t) + UP * 0.150, f, UP * math.cos(el) - o * math.sin(el), r.uniform(0.27, 0.40), 0.0145, STRAP, r.randrange(999), nx=1, ny=9, fold=0.4, droop=r.uniform(1.6, 2.4), follow=True)
    for x, far, low in ((-0.20, -0.165, -0.34), (0.06, -0.19, -0.52), (0.24, -0.170, -0.22), (-0.04, -0.175, -0.18)):
        P = smooth_line([(x * 0.2, -0.02, 0.155), (x * 0.6, -0.11, 0.270), (x * 0.9, far, 0.150), (x, far - 0.01, low * 0.4), (x * 1.05, far, low)], 18); end, d = C.stalk(P, 0.0018, 0.0012, 5, line=True); o0 = Vector(P[-1])
        for i in range(16): t = i / 15; w = i * GOLD; o = Vector((math.cos(w), math.sin(w), 0)); el = 0.1 + 1.0 * t; B.leaf(o0, o * math.cos(el) + UP * math.sin(el), UP * math.cos(el) - o * math.sin(el), r.uniform(0.09, 0.14), 0.009, STRAP, r.randrange(999), nx=1, ny=6, fold=0.4, droop=1.8, follow=True)
    for G, n in ((B, "leaves"), (C, "stalks")): 
        G.done(n, "leaf-dracaena")
    for v in [v for o in bpy.data.objects if o.name == "leaves" for v in o.data.vertices]:
        if v.co.y > 0.12: v.co.y = 0.12 + (v.co.y - 0.12) * 0.12


def trio():
    """Three landscapes above each other in one tall black frame. Family photos hang here in the real house."""
    k = _load("assets/art-kit/kit.py"); W, H = 0.28, 0.56; p = [k.ring("frame", (-W / 2, -H / 2, W / 2, H / 2), [(0, 0), (0, 0.020, 0.0012), (0.026, 0.020, 0.0012), (0.026, 0.014)], BLACK), k.slab("mat", W - 0.050, H - 0.050, 0.006, 0.0130, "paint-efeee9")]
    for i, z in enumerate((0.155, 0, -0.155)): p.append(k.picture("picture", 0.18, 0.12, 0.0133, f"art-study-trio-{i + 1}", box_=((-0.09, z - 0.06, 0.09, z + 0.06), (0, 0, 1, 1))))
    k.finish(p, "art", "shell"); k.slab("glass", W - 0.051, H - 0.051, 0.0150, 0.0165, "glass-clear", role="glass")


def wall_grille():
    """White return grille in two halves."""
    W = "enamel-white-warm"; p = [box("rim", lo, hi, W, 0.0015) for lo, hi in (((-0.20, -0.010, -0.125), (0.20, 0, -0.100)), ((-0.20, -0.010, 0.100), (0.20, 0, 0.125)), ((-0.20, -0.010, -0.101), (-0.175, 0, 0.101)), ((0.175, -0.010, -0.101), (0.20, 0, 0.101)), ((-0.009, -0.010, -0.101), (0.009, 0, 0.101)))]
    p.append(box("dark", (-0.176, -0.0012, -0.101), (0.176, 0, 0.101), "plastic-black-dull", 0))
    for i in range(17):
        z = -0.096 + 0.012 * i; q = box("slat", (-0.176, -0.0065, -0.0006), (0.176, 0.0065, 0.0006), W, 0); q.data.transform(Matrix.Translation((0, -0.0062, z)) @ Matrix.Rotation(math.radians(38), 4, "X")); p.append(q)
    fuse("grille", p)
