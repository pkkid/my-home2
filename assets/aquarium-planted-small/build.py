"""A small planted tank: black foot, clear glass, a pale lid that glows, and a slim black light bar on it. Moss, grass, a mossy stone, and orange fish.
The water is seen from the front (-Y) and both ends. Each fish is its own object and swims toward its own -Y."""
from kidkit import *


HW, HD, Z0, Z1, WATER = 0.250, 0.125, 0.034, 0.262, 0.236


def ground(x, y): return Z0 + 0.012 + 0.022 * (y + HD) / (2 * HD) + 0.006 * noise.noise(Vector((x * 9, y * 9, 2))) + 0.002 * noise.noise(Vector((x * 40, y * 40, 4)))


def inside(P): return [Vector((max(-HW + 0.008, min(HW - 0.008, p.x)), max(-HD + 0.008, min(HD - 0.010, p.y)), min(p.z, WATER - 0.003))) for p in P]


SLIM = lambda t: min(1, 5 * t + 0.25) * min(1, (1 - t) * 2.6) ** 0.8 if t < 1 else 0.0


def tank():
    k = "plastic-black-satin"; parts = [prism("foot", [(0, 0.2515, 0.1265, 0.004), (0.0015, 0.2540, 0.1290, 0.006), (0.034, 0.2550, 0.1300, 0.006), (0.0365, 0.2540, 0.1290, 0.005), (0.0365, 0.2470, 0.1220, 0.003)], k, 0.006)]
    for sx in (-1, 1): parts.append(box("trim", (sx * 0.2515 - 0.0022, HD - 0.004, 0.036), (sx * 0.2515 + 0.0022, HD + 0.0025, Z1), k, 0.0008))
    parts.append(box("backing", (-HW, HD - 0.0015, 0.036), (HW, HD + 0.0005, Z1), "backing-black", 0)); fuse("foot", parts); a, b, X, Y = 0.035, Z1, HW, HD
    pane("glass-front", [(-X, -Y, a), (X, -Y, a), (X, -Y, b), (-X, -Y, b)]); pane("glass-left", [(-X, Y, a), (-X, -Y, a), (-X, -Y, b), (-X, Y, b)]); pane("glass-right", [(X, -Y, a), (X, Y, a), (X, Y, b), (X, -Y, b)])
    e = [box("edge", (min(sx * X, sx * (X - 0.004)), -Y, a), (max(sx * X, sx * (X - 0.004)), -Y + 0.004, b), "glass-edge-aqua", 0.0006) for sx in (-1, 1)] + [box("wet", (-X, -Y + 0.0003, WATER - 0.0008), (X, -Y + 0.0010, WATER + 0.0006), "glass-edge-aqua", 0)]; fuse("glass-edges", e)
    bm = bmesh.new(); V = [[bm.verts.new((-X + 2 * X * i / 24, -Y + 2 * Y * j / 12, WATER + 0.0010 * noise.noise(Vector((i * 0.55, j * 0.6, 3))))) for i in range(25)] for j in range(13)]
    for j in range(12):
        for i in range(24): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    finish("water", bm, "glass-clear", "glass", 180, hard=False, fix=False)
    lid = [hoop("lid", [(0.0, Z1 - 0.006), (-0.004, Z1 - 0.004), (-0.005, Z1 + 0.004), (-0.003, Z1 + 0.0085), (0.0, Z1 + 0.0100), (0.0660, Z1 + 0.0100), (0.0672, Z1 + 0.0085), (0.0672, Z1 + 0.0062), (0.0050, Z1 + 0.0055), (0.0040, Z1 - 0.006)], HW + 0.002, HD + 0.002, 0.007, "glass-frosted-white", corner=4)]; fuse("lid", lid)
    pane("lid-glass", [(-HW + 0.064, -HD + 0.064, Z1 + 0.0072), (HW - 0.064, -HD + 0.064, Z1 + 0.0072), (HW - 0.064, HD - 0.064, Z1 + 0.0072), (-HW + 0.064, HD - 0.064, Z1 + 0.0072)])
    z = 0.292; p = [prism("bar", [(z + 0.0065, 0.176, 0.0240, 0.003), (z + 0.0075, 0.178, 0.0255, 0.004), (z + 0.0165, 0.178, 0.0255, 0.004), (z + 0.0180, 0.1765, 0.0240, 0.003)], "plastic-black-satin", 0.004, center=(0, 0.012))]
    for s in (-1, 1): p.append(rod("leg", round_corners([(s * 0.170, 0.012, z + 0.011), (s * 0.222, 0.012, z + 0.011), (s * 0.236, 0.012, Z1 + 0.0100)], 0.008, 4), 0.0028, "metal-chrome-brushed", 8)); p.append(prism("pad", [(Z1 + 0.0098, 0.007, 0.012), (Z1 + 0.0135, 0.0065, 0.0115)], "plastic-black-satin", 0.003, center=(s * 0.236, 0.012)))
    fuse("light-bar", p); box("led", (-0.170, -0.0065, z + 0.0035), (0.170, 0.0305, z + 0.0066), "bulb-warm", 0.0008, role="light")


def gravel():
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); nx, ny = 34, 16; X, Y = HW - 0.0008, HD - 0.0018; V = [[bm.verts.new((-X + 2 * X * i / nx, -Y + 2 * Y * j / ny, ground(-X + 2 * X * i / nx, -Y + 2 * Y * j / ny))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    for r in ([V[0][i] for i in range(nx + 1)], [V[j][nx] for j in range(ny + 1)], [V[j][0] for j in range(ny, -1, -1)]):
        low = [bm.verts.new((v.co.x, v.co.y, 0.0365)) for v in r]
        for i in range(len(r) - 1): bm.faces.new((low[i], low[i + 1], r[i + 1], r[i]))
    for f in bm.faces:
        f.normal_update()
        for l in f.loops: c = l.vert.co; l[uv].uv = ((c.x + (c.y if abs(f.normal.x) > 0.5 else 0)) / 0.2, (c.y if f.normal.z > 0.5 else c.z) / 0.2)
    finish("gravel", bm, "gravel-dark", "shell", 60, hard=False, fix=False); r = random.Random(3); P = []
    for i in range(46): x, y = r.uniform(-0.235, 0.235), r.uniform(-0.115, 0.02); P.append(stone("pebble", (x, y, ground(x, y) + 0.001), (r.uniform(0.004, 0.009), r.uniform(0.004, 0.007), 0.004), r.choice(("gravel-dark", "stone-dark", "gravel-dark", "gravel-river-tan")), i, 1, 0.2, "shell", r.uniform(0, 6)))
    fuse("pebbles", P); fuse("stones", [stone("stone", (0.135, -0.030, ground(0.135, -0.03) + 0.012), (0.075, 0.058, 0.060), "stone-dark", 7, 3, 0.4, "shell"), stone("stone", (-0.09, 0.03, ground(-0.09, 0.03) + 0.012), (0.12, 0.075, 0.055), "stone-dark", 12, 3, 0.4, "shell"), stone("stone", (0.040, -0.070, ground(0.04, -0.07) + 0.004), (0.028, 0.020, 0.018), "gravel-river-tan", 4, 2, 0.2, "shell")])


def plants():
    r = random.Random(11); L = Leaves(6)
    def tuft(c, spread, n, size, cells, wide=0.12):       # moss: hundreds of tiny feathery shoots around a middle
        for i in range(n):
            a, e = r.uniform(0, 6.283), math.asin(r.uniform(-0.15, 1.0)); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); k = r.uniform(0.62, 1.0) * (1 + 0.28 * noise.noise(Vector(c) * 20 + d * 2.1)); q = Vector(c) + Vector((d.x * spread[0], d.y * spread[1], d.z * spread[2])) * k; w = (d + Vector((r.gauss(0, 0.45), r.gauss(0, 0.45), 0.35 + r.gauss(0, 0.3)))).normalized(); s = size * r.uniform(0.6, 1.25)
            L.leaf(inside([q, q + w * s * 0.5 + Vector((0, 0, s * 0.10)), q + w * s]), s * wide, SLIM, r.choice(cells), (r.gauss(0, 1), r.gauss(0, 1), 1), 1, 0.1, thick=0.0002, seed=i)
    tuft((-0.090, 0.030, ground(-0.09, 0.03) + 0.035), (0.098, 0.062, 0.100), 560, 0.022, (3, 5, 5, 4)); tuft((-0.150, 0.045, 0.085), (0.055, 0.045, 0.060), 140, 0.021, (3, 5, 4)); tuft((-0.030, 0.050, 0.100), (0.060, 0.040, 0.075), 160, 0.022, (5, 5, 3))
    tuft((0.135, -0.030, ground(0.135, -0.03) + 0.018), (0.040, 0.031, 0.033), 190, 0.012, (3, 5, 4), 0.20)
    for i in range(105):                                  # fine grass along the back and in the right corner
        x = r.uniform(-0.235, 0.235) if i % 3 else r.uniform(0.13, 0.235); y = r.uniform(0.045, 0.108); z = ground(x, y) - 0.003; h = r.uniform(0.045, 0.15) * (1.15 if x > 0.05 else 0.8); a = r.uniform(0, 6.283); b = r.uniform(0.01, 0.035); P = bend([(x, y, z), (x + b * 0.25 * math.cos(a), y + b * 0.2 * math.sin(a), z + h * 0.55), (x + b * math.cos(a), y + b * 0.6 * math.sin(a), z + h)], 3)
        L.leaf(inside(P), r.uniform(0.0016, 0.0030), SLIM, r.choice((2, 3, 5)), (math.sin(a), -1, 0.1), 1, 0.15, thick=0.0002, seed=i, twist=r.uniform(-0.8, 0.8))
    for x, y, h, k in ((0.065, 0.055, 0.150, 1), (0.090, 0.075, 0.165, 2), (0.205, 0.030, 0.130, 3), (0.185, 0.070, 0.160, 4), (0.030, 0.080, 0.170, 5)):      # stems with small round leaves in pairs
        z = ground(x, y) - 0.003; S = inside(bend([(x, y, z), (x + 0.004, y, z + h * 0.5), (x - 0.003, y - 0.004, z + h)], 7)); L.stalk(S, 0.0010, 0.0006, 4, 4)
        for i in range(2, len(S)):
            for s in (0, 1): a = i * 1.45 + k + s * math.pi; d = Vector((math.cos(a), math.sin(a), 0.55)); L.leaf(inside([S[i], S[i] + d * 0.007, S[i] + d * 0.013 + Vector((0, 0, -0.002))]), 0.0075, lambda t: math.sin(math.pi * max(0.02, min(0.999, t)) ** 0.8), r.choice((1, 3, 4)), (0, 0, 1), 1, 0.15, seed=i)
    L.done("plants", "leaf-aquatic")


def fish_mesh(name, length, row):
    """Head toward -Y. A slim little body with fins, seen in the picture `fish-orange`."""
    H = [(0.0, 0.010, 0.55), (0.03, 0.042, 0.55), (0.10, 0.080, 0.555), (0.22, 0.108, 0.55), (0.36, 0.114, 0.545), (0.52, 0.095, 0.55), (0.68, 0.062, 0.555), (0.80, 0.040, 0.56)]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = length; at = lambda s, x, h: Vector((x * L, (s - 0.42) * L, (h - 0.55) * L)); rings = []; sides = 8
    tex = lambda s, h: (0.02 + s * 0.98, (0.5 if row == 0 else 0.0) + 0.5 * max(0.02, min(0.98, 0.5 + (h - 0.55) * 3.2)))
    for s, hh, m in H: rings.append([(bm.verts.new(at(s, math.sin(a) * hh * 0.5, m - math.cos(a) * hh)), tex(s, m - math.cos(a) * hh)) for a in (2 * math.pi * k / sides for k in range(sides))])
    def face(q):
        f = bm.faces.new([v for v, _ in q]); f.smooth = True
        for l, (_, t) in zip(f.loops, q): l[uv].uv = t
    for a, b in zip(rings, rings[1:]):
        for k in range(sides): face([a[k], b[k], b[(k + 1) % sides], a[(k + 1) % sides]])
    face(rings[0]); face(rings[-1][::-1])
    def fin(pts, x=0.0, slope=0.0):
        for flip in (0, 1): q = [(bm.verts.new(at(s, x + slope * (s - pts[0][0]) + (0.0015 if flip else -0.0015), h)), (0.90 + 0.09 * (s % 0.2) / 0.2, tex(s, h)[1])) for s, h in pts]; face(q if flip else q[::-1])
    fin([(0.78, 0.59), (0.86, 0.63), (0.97, 0.70), (1.0, 0.69), (0.94, 0.61), (0.92, 0.56)]); fin([(0.78, 0.53), (0.92, 0.56), (0.94, 0.50), (1.0, 0.42), (0.97, 0.41), (0.86, 0.49)]); fin([(0.36, 0.65), (0.42, 0.75), (0.50, 0.74), (0.58, 0.63)]); fin([(0.54, 0.47), (0.70, 0.50), (0.68, 0.43), (0.58, 0.39)])
    for s in (-1, 1): fin([(0.24, 0.52), (0.29, 0.47), (0.36, 0.44), (0.36, 0.49), (0.30, 0.525)], s * 0.055, s * 0.28)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(material("fish-orange")); me.set_sharp_from_angle(angle=math.radians(60)); return me


def build():
    tank(); gravel(); plants(); M = [fish_mesh("fish-a", 0.030, 0), fish_mesh("fish-b", 0.028, 1)]
    for i, (x, y, z, turn, k) in enumerate(((0.150, -0.060, 0.165, 70, 0), (0.060, -0.030, 0.185, -95, 1), (-0.010, -0.075, 0.130, 80, 0), (0.100, -0.080, 0.105, -70, 1), (-0.130, -0.080, 0.190, 100, 1), (0.200, -0.050, 0.200, -110, 0))):
        o = bpy.data.objects.new(f"fish-{i + 1:02d}", M[k]); bpy.context.scene.collection.objects.link(o); o["role"] = "dynamic"; o.location = (x, y, z); o.rotation_euler = (math.radians((i * 37 % 13) - 6), 0, math.radians(turn))
