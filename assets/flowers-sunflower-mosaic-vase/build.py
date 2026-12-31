"""Three cloth sunflowers, two yellow and one orange, with a few leaves, in a round vase of white glass shards."""
from bl.common import *
from silk import *


def head(P, H, F, at, axis, R, cell, seed):
    """Two rings of pointed petals behind a domed heart, green cloth leaflets behind them."""
    r = random.Random(seed); a, x, y = axes(axis); at = Vector(at); rh = R * 0.40
    for ring, (n, L, el, cup) in enumerate(((17, R * 0.70, -0.02, 0.10), (16, R * 0.64, 0.22, 0.25))):
        for i in range(n):
            w = (i + 0.5 * ring) * 2 * math.pi / n + r.uniform(-0.07, 0.07); o = x * math.cos(w) + y * math.sin(w); e = el + r.uniform(-0.10, 0.12); P.leaf(at + o * rh * 0.82 + a * 0.0010 * ring, o * math.cos(e) + a * math.sin(e), a * math.cos(e) - o * math.sin(e), L * r.uniform(0.92, 1.08), R * 0.27 * r.uniform(0.9, 1.1), OVAL, cell + (i + ring) % 2 + 4 * r.randrange(99), nx=1, ny=4, fold=0.30, droop=0.25 + r.uniform(-0.2, 0.4), twist=r.uniform(-0.25, 0.25), thick=0.0006, follow=True)
    for i in range(9): w = i * 2 * math.pi / 9 + 0.2; o = x * math.cos(w) + y * math.sin(w); F.leaf(at - a * 0.004 + o * 0.004, o - a * 0.15, a, R * 0.62, R * 0.24, LANCE, i, nx=1, ny=3, fold=0.2, droop=0.3, thick=0.0006, follow=True)
    d = lathe("heart", [(0, -0.004), (rh * 0.7, -0.003), (rh, 0.001), (rh * 0.98, 0.0045), (rh * 0.80, 0.0080), (rh * 0.50, 0.0086), (rh * 0.22, 0.0072), (0, 0.0066)], "heart-sunflower", segments=24, role="dynamic"); uv = d.data.uv_layers.get("UVMap") or d.data.uv_layers.new(name="UVMap")
    for l in d.data.loops: c = d.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (0.5 + c.x / rh * 0.485, 0.5 + c.y / rh * 0.485)
    smooth(d, 60); return place(d, at, a)


def build():
    R, zc = 0.050, 0.046; side = [(0.0, 0.0006), (0.026, 0.0006), (0.0275, 0.0018)] + [(R * math.cos(q), zc + R * 0.94 * math.sin(q)) for q in (math.radians(-68 + 128 * i / 14) for i in range(15))] + [(0.0212, 0.0945), (0.0205, 0.100), (0.0222, 0.1060), (0.0218, 0.1075), (0.0202, 0.1068), (0.0180, 0.098), (0.0190, 0.088)]
    turned("vase", side, "mosaic-shards-white", segments=48, angle=60, role="dynamic"); P, S, F, G = Green(), Green(), Green(), Green(); hearts = []
    for k, (at, ax, r_, cell) in enumerate((((-0.048, -0.022, 0.222), (-0.42, -0.86, 0.30), 0.052, 0), ((0.042, 0.006, 0.236), (0.50, -0.60, 0.62), 0.050, 0), ((0.008, -0.046, 0.176), (0.10, -0.96, 0.22), 0.054, 2))):
        at, ax = Vector(at), Vector(ax).normalized(); S.stalk([(0.008 * (k - 1), 0.004, 0.070), Vector((at.x * 0.3, 0.012, 0.150)), at - ax * 0.055 + UP * 0.004, at - ax * 0.003], 0.0024, 0.0024, 7, 9); hearts.append(head(P, None, G, at, ax, r_, cell, 5 + k))
    for k, (tip, l) in enumerate((((-0.075, 0.010, 0.150), 0.062), ((0.078, -0.012, 0.150), 0.064), ((0.022, 0.050, 0.190), 0.058), ((-0.030, 0.045, 0.215), 0.055))): tip = Vector(tip); base = Vector((tip.x * 0.12, tip.y * 0.12, 0.095)); e, d = S.stalk([base, base.lerp(tip, 0.5) + UP * 0.022, base.lerp(tip, 0.62) + UP * 0.012], 0.0014, 0.0011, 5, 5); F.leaf(e, tip - base, UP, l, l * 0.62, OVAL, k, nx=2, ny=6, fold=0.18, droop=0.8, wave=0.03, thick=0.0006, follow=True)
    fuse("hearts", hearts)["role"] = "dynamic"; G.done("sepals", "leaf-silk-small"); P.done("petals", "petal-sunflower"); F.done("leaves", "leaf-silk-dark"); S.done("stems", "stem-green")
