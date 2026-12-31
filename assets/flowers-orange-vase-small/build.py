"""Two orange chrysanthemums, one higher than the other, with a few leaves, in a small white vase."""
from bl.common import *
from potted import *

PETAL = curve_of([(0, 0.55), (0.25, 0.75), (0.60, 1.0), (0.85, 0.85), (0.95, 0.5), (1, 0.15)])


def bloom(P, at, axis, R, seed, n=112):
    """Petals in a spiral: the outer ones lie flat and bend down, the inner ones stand up and curl over the heart."""
    r = random.Random(seed); axis = Vector(axis).normalized(); x = axis.orthogonal().normalized(); y = axis.cross(x); at = Vector(at)
    for i in range(n):
        t = (i / (n - 1)) ** 0.62; a = i * GOLD + r.uniform(-0.12, 0.12); out = x * math.cos(a) + y * math.sin(a); el = 1.50 - 1.62 * t + r.uniform(-0.10, 0.10); L = R * (0.36 + 0.64 * t ** 0.8) * r.uniform(0.92, 1.06); f = out * math.cos(el) + axis * math.sin(el); up = axis * math.cos(el) - out * math.sin(el)
        P.leaf(at + out * (0.0012 + 0.0055 * t) + axis * (0.0070 * (1 - t) + r.uniform(0, 0.001)), f, up, L, 0.0076 * r.uniform(0.85, 1.12) * (0.72 + 0.28 * t), PETAL, r.randrange(999), nx=1, ny=5, fold=0.55, droop=-1.25 * (1 - t) - 0.15 + 0.75 * t ** 3, thick=0.0004, twist=r.uniform(-0.35, 0.35), follow=True)


def build():
    h = 0.118; side = [(0.026, 0.0), (0.0285, 0.0015), (0.033, 0.014), (0.0362, 0.032), (0.0352, 0.050), (0.0290, 0.070), (0.0205, 0.088), (0.0165, 0.100), (0.0168, 0.110), (0.0190, h - 0.0012), (0.0184, h), (0.0172, h - 0.0006), (0.0148, 0.108), (0.0142, 0.098), (0.012, 0.085)]
    turned("vase", [(0, 0.0004)] + side, "ceramic-white-satin", segments=44, angle=60, role="dynamic"); G, P, F = Green(), Green(), Green(); r = random.Random(4)
    for k, (top, ax, R, seed) in enumerate((((0.020, 0.008, 0.272), (0.25, -0.55, 0.85), 0.040, 3), ((-0.022, -0.016, 0.206), (-0.45, -0.70, 0.60), 0.036, 8))):
        top, ax = Vector(top), Vector(ax).normalized(); base = top - ax * 0.007; end, d = G.stalk([(0.004 * (1 - 2 * k), 0.003, 0.06), (top.x * 0.4, top.y * 0.3, 0.13), base - ax * 0.045, base], 0.0021, 0.0019, sides=7, steps=10)
        cup = place(lathe("cup", [(0, -0.004), (0.004, -0.003), (0.0085, 0.002), (0.0105, 0.007), (0, 0.0075)], "stem-green", segments=14, role="dynamic"), base, ax); bloom(P, top - ax * 0.002, ax, R, seed)
        for j in range(4 if k == 0 else 3):
            t = 0.30 + 0.17 * j; z = 0.115 + (top.z - 0.135) * t; a = 2.1 * j + 1.3 * k + 0.5; o = Vector((math.cos(a), math.sin(a), 0.55)).normalized(); s = Vector((top.x * t * 0.8, top.y * t * 0.8, z)); e, d = G.stalk([s, s + o * 0.010, s + o * 0.018], 0.0010, 0.0008, sides=5, steps=3)
            for q, l in ((0, 0.046), (0.75, 0.030), (-0.75, 0.030)): f = Vector(d); f.rotate(Matrix.Rotation(q, 3, "Z")); F.leaf(e, f, UP, l, l * 0.50, SPOON, j * 7 + k, nx=2, ny=6, fold=0.25, droop=0.7, wave=0.05, ripples=5, thick=0.0005)
    G.done("stems", "stem-green"); P.done("petals", "petal-mum-orange", angle=60); F.done("leaves", "leaf-mum")
