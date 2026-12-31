"""Shared by what lies in the kitchen cupboards: cutlery, cereal in a bowl, pots and their lids."""
import pathlib, random, sys
from garagekit import *
STEEL = "metal-aluminum-satin"


def rim_loop(x0, x1, half, n=7):
    """Half widths along a stretch with a round end: (x, half width)."""
    return [(x0 + (x1 - x0) * k / (n - 1), half * math.sqrt(max(0.0, 1 - (1 - 2 * k / (n - 1)) ** 2))) for k in range(n)]


def strip(rows, thick=0.0011, mat=STEEL, dish=0.0, name="steel"):
    """A stamped piece of steel along +X. rows: (x, half width, height, how deep its middle is pressed down)."""
    v, f, n = [], [], 7
    for x, w, z, deep in rows:
        for s in range(n): t = -1 + 2 * s / (n - 1); v.append((x, w * t, z - deep * (1 - t * t)))
        for s in range(n): t = -1 + 2 * s / (n - 1); v.append((x, w * t * 0.96, z - deep * (1 - t * t) - thick))
    m = 2 * n
    for k in range(len(rows) - 1):
        a, b = k * m, (k + 1) * m
        for s in range(n - 1): f += [(a + s, b + s, b + s + 1, a + s + 1), (a + n + s, a + n + s + 1, b + n + s + 1, b + n + s)]
        f += [(a, a + n, b + n, b), (a + n - 1, b + n - 1, b + 2 * n - 1, a + 2 * n - 1)]
    for a, back in ((0, False), ((len(rows) - 1) * m, True)):
        for s in range(n - 1): q = (a + s, a + s + 1, a + n + s + 1, a + n + s); f.append(q[::-1] if back else q)
    o = mesh(name, v, f, mat, 60, sharp=False, role="dynamic"); world_uv(o); return o


def handle(x0, x1, z=0.0, up=0.007):
    """Narrow neck, wider toward its round end, lifted in the middle."""
    out = []
    for k in range(9):
        t = k / 8; w = 0.0034 + 0.0058 * max(0, t - 0.12) ** 1.1; out.append((x0 + (x1 - x0) * t * 0.965, w, z + up * math.sin(math.pi * min(1, t * 1.15)) ** 1, 0.0))
    w = out[-1][1]; return out + [(x1 - 0.0022, w * 0.72, out[-1][2], 0.0), (x1, w * 0.22, out[-1][2], 0.0)]


def spoon(k=1.0):
    """A soup spoon, 0.19 m long: its bowl at the origin side, the handle toward +X. It lies on z 0."""
    B = [(0.0, 0.003, 0.0095, 0.0)] + [(0.0015 + 0.053 * t, 0.0195 * math.sin(math.pi * min(0.999, t ** 0.86)) ** 0.62 + 0.0012, 0.0095 - 0.0012 * math.sin(math.pi * t), 0.0072 * math.sin(math.pi * t) ** 0.8) for t in (0.06, 0.16, 0.3, 0.45, 0.6, 0.75, 0.88, 0.96)]
    o = strip(B + handle(0.058, 0.19, 0.0095, 0.006)); o.data.transform(Matrix.Diagonal((k, k, k, 1))); return o


def fork():
    P = [strip(handle(0.052, 0.195, 0.006, 0.006)), strip([(0.026, 0.0118, 0.0040, 0.001), (0.034, 0.0122, 0.0030, 0.001), (0.044, 0.0085, 0.0036, 0.0005), (0.053, 0.0036, 0.0060, 0)])]
    for s in (-1.5, -0.5, 0.5, 1.5): t = strip([(0.0, 0.0008, 0.0095, 0), (0.006, 0.0014, 0.0072, 0), (0.016, 0.0018, 0.0050, 0), (0.028, 0.0021, 0.0040, 0)]); t.data.transform(Matrix.Translation((0, s * 0.0061, 0))); P.append(t)
    return P


def knife():
    return [strip([(0.0, 0.0010, 0.0024, 0), (0.004, 0.0050, 0.0024, 0), (0.014, 0.0086, 0.0024, 0), (0.05, 0.0098, 0.0024, 0), (0.100, 0.0090, 0.0024, 0), (0.108, 0.0060, 0.0026, 0)], 0.0010), strip([(0.106, 0.0050, 0.0042, 0), (0.125, 0.0052, 0.0044, 0), (0.17, 0.0072, 0.0044, 0), (0.212, 0.0086, 0.0044, 0), (0.219, 0.0070, 0.0042, 0), (0.222, 0.002, 0.0038, 0)], 0.0042)]


def lay(parts, at, turn=0.0, tilt=0.0, flip=False):
    """Puts copies of parts somewhere. turn around z, tilt around the long axis."""
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X")
    for p in flat([parts]): p.data.transform(m)
    return parts


# ------------------------------------------------ cereal

def ring(r, t, mat):
    v, f, n, m = [], [], 9, 5
    for i in range(n):
        a = i * math.tau / n
        for j in range(m): b = j * math.tau / m; v.append(((r + t * math.cos(b)) * math.cos(a), (r + t * math.cos(b)) * math.sin(a), t * math.sin(b)))
    for i in range(n):
        for j in range(m): f.append((i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m))
    return mesh("ring", v, f, mat, 80, sharp=False, role="dynamic")


def flake(r, size):
    """A curled corn flake."""
    n = 8; bend = r.uniform(0.25, 0.6); v = [(0, 0, 0)] + [(size * r.uniform(0.8, 1.2) * math.cos(a), size * 0.75 * r.uniform(0.8, 1.2) * math.sin(a), bend * size * math.cos(a) ** 2 + r.uniform(-0.1, 0.1) * size) for a in (i * math.tau / n for i in range(n))]
    k = len(v); v += [(x, y, z - 0.0009) for x, y, z in v]; f = [(0, i + 1, (i + 1) % n + 1) for i in range(n)]; f += [(k, k + (i + 1) % n + 1, k + i + 1) for i in range(n)] + [(i + 1, k + i + 1, k + (i + 1) % n + 1, (i + 1) % n + 1) for i in range(n)]
    return mesh("flake", v, f, "food-cereal-golden", 50, sharp=False, role="dynamic")


def lump(r, size, mat, squash=0.8):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size)
    for v in bm.verts: v.co *= r.uniform(0.75, 1.2); v.co.z *= squash
    me = bpy.data.meshes.new("lump"); bm.to_mesh(me); bm.free(); o = add("lump", me, mat, role="dynamic"); smooth(o, 80); return o


def moon(size, mat):
    n = 7; out = [(size * math.cos(a), size * math.sin(a)) for a in (math.radians(-110 + 220 * k / (n - 1)) for k in range(n))]; inn = [(size * 0.42 + 0.78 * size * math.cos(a), 0.80 * size * math.sin(a)) for a in (math.radians(228 - 96 * k / (n - 3)) for k in range(n - 2))]; P = [(x, y) for x, y in out + [(p[0] - size * 0.2, p[1]) for p in inn[::-1]][::-1]]
    h = size * 0.36; k = len(P); v = [(x, y, -h) for x, y in P] + [(x * 0.9, y * 0.94, h) for x, y in P]; f = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    return mesh("moon", v, f, mat, 40, sharp=False, role="dynamic")


KINDS = ("golden loops", "berry flakes", "oat clusters", "cocoa moons")


def heap(kind, radius, seed=3):
    """Cereal in a bowl: a flat bed that fills the bowl up to z 0, and loose pieces on it, a little higher in the middle."""
    r = random.Random(seed + kind); bed = "food-cereal-cocoa" if kind == 3 else "food-oats" if kind == 2 else "food-cereal-golden"; P = [turned([(radius * 0.965, -0.004), (radius * 0.80, -0.0005), (radius * 0.4, 0.004), (0, 0.0055)], (0, 0, 0), (0, 0, 1), bed, 20, 80, role="dynamic")]
    count = (58, 46, 36, 62)[kind]
    for i in range(count):
        d = radius * 0.93 * math.sqrt((i + 0.5) / count); a = i * 2.39996 + r.uniform(-0.2, 0.2); z = 0.0055 * (1 - (d / radius) ** 2) + 0.0008
        if kind == 0: o = ring(0.0052, 0.0022, bed); z += 0.0012
        elif kind == 1: o = lump(r, 0.0052, "food-berry-dried", 0.7) if i % 5 == 2 else flake(r, r.uniform(0.0085, 0.0115)); z += 0.0016
        elif kind == 2: o = join("cluster", [lump(r, r.uniform(0.0060, 0.0082), "food-oats"), *[lay(lump(r, 0.0042, "food-oats"), (r.uniform(-0.007, 0.007), r.uniform(-0.007, 0.007), r.uniform(0, 0.004))) for _ in range(2)]]); z += 0.0012
        else: o = moon(0.0066, bed); z += 0.0012
        o.data.transform(Matrix.Translation((d * math.cos(a), d * math.sin(a), z)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(r.uniform(-0.55, 0.55), 4, "X")); P.append(o)
    return P


# ------------------------------------------------ pots

def pot(r, h, wall=0.0016, mat="steel-brushed", inner="metal-aluminum-satin", at=(0, 0, 0)):
    """A straight pot with a rolled rim: outside and inside."""
    return [turned([(0, 0), (r * 0.93, 0), (r * 0.985, 0.0025), (r, 0.009), (r, h - 0.004), (r + 0.0022, h - 0.0016), (r + 0.0026, h)], at, (0, 0, 1), mat, 56, 50, role="dynamic"), turned([(r + 0.0026, h), (r + 0.0012, h + 0.0008), (r - wall, h - 0.002), (r - wall, 0.012), (r * 0.95 - wall, 0.0052), (0, 0.0045)], at, (0, 0, 1), inner, 56, 50, role="dynamic")]


def lid(r, z, mat="steel-brushed", rise=0.014):
    """A domed lid with a knob, on a rim at height z."""
    return [turned([(r - 0.004, -0.007), (r - 0.0045, 0.0), (r + 0.0035, 0.0012), (r + 0.0035, 0.0028), (r * 0.94, 0.0042), (r * 0.6, rise * 0.75), (0.013, rise)], (0, 0, z), (0, 0, 1), mat, 56, 50, role="dynamic"), turned([(0.0085, rise - 0.001), (0.0065, rise + 0.006), (0.0085, rise + 0.012), (0.0165, rise + 0.018), (0.0175, rise + 0.023), (0.014, rise + 0.0265), (0, rise + 0.0275)], (0, 0, z), (0, 0, 1), "plastic-black-satin", 24, 50, role="dynamic")]


def ear(r, z, side):
    """A loop handle at the side of a pot."""
    w = 0.036; return pipe([(side * (r - 0.001), -w, z - 0.004), (side * (r + 0.030), -w, z), (side * (r + 0.030), w, z), (side * (r - 0.001), w, z - 0.004)], 0.0036, STEEL, bend=0.016, segments=8, steps=4, role="dynamic")


def grip(r, z, length):
    """A long handle toward -Y: a steel neck and a black end."""
    line = [V(q) for q in ((0, -r + 0.002, z), (0, -r - 0.022, z + 0.004), (0, -r - 0.05, z + 0.010))]; far = [V(q) for q in ((0, -r - 0.045, z + 0.009), (0, -r - 0.07, z + 0.0135), (0, -r - length * 0.7, z + 0.021), (0, -r - length + 0.012, z + 0.022), (0, -r - length, z + 0.021))]
    return [pipe(line, [0.0078, 0.0055, 0.0060], STEEL, segments=12, squash=(1.0, 0.6), role="dynamic"), pipe(far, [0.0078, 0.0098, 0.0112, 0.0105, 0.0060], "plastic-black-satin", segments=14, squash=(1.0, 0.66), role="dynamic")]
