"""Planted aquarium, 48 inches wide, on a black wooden stand. The rim of the tank is at 1.24 m, the lamps and leaves rise above it.
Each fish is its own object, swims toward its own -Y, and has its origin in the middle of its body."""
from hallkit import *

HW, HD, Z0, Z1, WATER = 0.615, 0.235, 0.710, 1.240, 1.160      # half width, half depth, underside and top of the tank
IX, IY = 0.594, 0.214                                         # inside of the glass
BLACK, EDGE = "plastic-black-satin", "glass-edge-aqua"


def ground(x, y):
    """Top of the gravel: rises toward the back and dips here and there."""
    n = lambda k, s: noise.noise(Vector((x * k, y * k, s)))
    return 0.760 + 0.044 * max(0, (y + IY) / (2 * IY)) ** 0.8 + 0.010 * n(4.5, 2.0) + 0.0045 * n(13, 5.0) + 0.0022 * n(38, 9.0) + 0.010 * max(0, x / IX - 0.55) * (1 if y > -0.05 else 0.4)


def stand():
    W = "wood-ebony"; p = [board("side", (s * 0.585, -0.214, 0.004), (s * 0.565, 0.214, 0.640), W, "z", 0.0012, 1 + s) for s in (-1, 1)] + [board("back", (-0.565, 0.196, 0.004), (0.565, 0.212, 0.640), W, "x", 0.0008, 5)]
    for i, (a, b) in enumerate(((-0.565, -0.452), (-0.043, 0.043), (0.452, 0.565))): p.append(board("stile", (a, -0.214, 0.050), (b, -0.196, 0.640), W, "z", 0.0010, 6 + i))
    p += [board("rail", (-0.452, -0.2135, 0.590), (0.452, -0.196, 0.640), W, "x", 0.0008, 11), board("rail", (-0.452, -0.2135, 0.050), (0.452, -0.196, 0.085), W, "x", 0.0008, 12), board("dark", (-0.46, -0.194, 0.05), (0.46, -0.188, 0.62), W, "x", 0, 14)]
    for s in (-1, 1):                                      # two door panels of five grooved planks, laid on the front
        lo = 0.047 if s > 0 else -0.450; w = 0.403 / 5
        for i in range(5): p.append(board("plank", (lo + i * w + 0.0001, -0.2320, 0.069), (lo + (i + 1) * w - 0.0001, -0.2150, 0.612), W, "z", 0.0026, 20 + i + 7 * s))
    for z0, z1, w, d, k in ((0.0, 0.060, 0.598, 0.2255, 40), (0.628, 0.7095, 0.6148, 0.2345, 44)):      # base and cap, mitred around the corners
        p += [board("band", (-w, -d, z0), (w, -d + 0.019, z1), W, "x", 0.0024, k), board("band", (-w, d - 0.012, z0), (w, d, z1), W, "x", 0.0024, k + 1)]
        p += [board("band", (s * w, -d + 0.0192, z0), (s * (w - 0.019), d - 0.0122, z1), W, "y", 0.0024, k + 2 + s) for s in (-1, 1)]
    p.append(board("top", (-0.597, -0.217, 0.690), (0.597, 0.223, 0.7085), W, "x", 0, 50)); fuse("stand", p)


def tank():
    g = 0.0005; rims = [hoop("rim", [(0.0012, Z0 + g), (0, Z0 + 0.0022), (0, Z0 + 0.036), (0.0016, Z0 + 0.0395), (0.0045, Z0 + 0.0405), (0.0098, Z0 + 0.0405), (0.0108, Z0 + 0.0395), (0.0112, Z0 + 0.010), (0.030, Z0 + 0.008), (0.030, Z0 + g)], HW, HD, 0.007, BLACK),
                        hoop("rim", [(0.0100, Z1 - 0.0400), (0.0040, Z1 - 0.0400), (0.0008, Z1 - 0.0388), (0, Z1 - 0.0360), (0, Z1 - 0.0030), (0.0010, Z1 - 0.0008), (0.0034, Z1), (0.0100, Z1), (0.0118, Z1 - 0.0010), (0.0124, Z1 - 0.0070), (0.0255, Z1 - 0.0078), (0.0268, Z1 - 0.0088), (0.0268, Z1 - 0.0115), (0.0212, Z1 - 0.0125), (0.0212, Z1 - 0.0300), (0.0100, Z1 - 0.0300)], HW, HD, 0.007, BLACK),
                        box("brace", (-0.0205, -0.2135, Z1 - 0.0130), (0.0205, 0.2135, Z1 - 0.0052), BLACK, 0.0018)]
    fuse("rims", rims); X, Y, a, b = 0.6045, 0.2245, Z0 + 0.012, Z1 - 0.012
    pane("glass-front", [(-X, -Y, a), (X, -Y, a), (X, -Y, b), (-X, -Y, b)]); pane("glass-left", [(-X, Y, a), (-X, -Y, a), (-X, -Y, b), (-X, Y, b)]); pane("glass-right", [(X, -Y, a), (X, Y, a), (X, Y, b), (X, -Y, b)])
    e = [box("edge", (sx * 0.6040, sy * 0.2240, a), (sx * 0.5962, sy * 0.2150, b), EDGE, 0.0008) for sx in (-1, 1) for sy in (-1, 1)]
    e += [box("wet", (-IX, -0.2236, WATER - 0.0010), (IX, -0.2226, WATER + 0.0008), EDGE, 0), *(box("wet", (s * 0.6036, -0.2150, WATER - 0.0010), (s * 0.6026, 0.2140, WATER + 0.0008), EDGE, 0) for s in (-1, 1))]; fuse("glass-edges", e)
    box("backing", (-0.6030, 0.2150, a), (0.6030, 0.2235, b), "backing-black", 0); box("bed", (-0.596, -0.216, Z0 + 0.010), (0.596, 0.215, Z0 + 0.013), "backing-black", 0)
    bm = bmesh.new(); nx, ny = 40, 15; V = []                # still water with the faint swell of the filter
    for j in range(ny + 1):
        V.append([])
        for i in range(nx + 1):
            x, y = -0.6035 + 1.207 * i / nx, -0.2235 + 0.4380 * j / ny; V[-1].append(bm.verts.new((x, y, WATER + 0.0011 * noise.noise(Vector((x * 11, y * 11, 3))) + 0.0005 * noise.noise(Vector((x * 34, y * 34, 8))))))
    for j in range(ny):
        for i in range(nx): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    finish("water", bm, "glass-clear", "glass", 180, hard=False, fix=False)


def lid():
    z = Z1 - 0.0055; parts, edges = [], []
    for s in (-1, 1):
        a, b = sorted((s * 0.0225, s * 0.6015)); m = (a + b) / 2
        for n, y0, y1 in (("front", -0.2215, -0.0165), ("back", 0.0045, 0.1300)):
            pane(f"lid-{n}-{'left' if s < 0 else 'right'}", [(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)]); edges += [box("lip", (a, y0 - 0.0005, z - 0.0035), (b, y0 + 0.0006, z), EDGE, 0), box("lip", (a, y1 - 0.0006, z - 0.0035), (b, y1 + 0.0005, z), EDGE, 0)]
        hx = -0.320 if s < 0 else 0.335; h = prism("handle", [(z, 0.031, 0.0095, 0.004), (z + 0.0035, 0.031, 0.0095, 0.004), (z + 0.0050, 0.028, 0.0060, 0.004), (z + 0.0105, 0.0265, 0.0052, 0.004), (z + 0.0125, 0.0250, 0.0040, 0.003)], BLACK, center=(hx, -0.196)); parts.append(h)
        for y in (-0.0150, 0.0010): parts.append(box("holder", (a, y, z - 0.0040), (b, y + 0.0032, z + 0.0062), "metal-aluminum-satin", 0.0006))
        for x in (a + 0.004, b - 0.004): parts.append(box("cap", (x - 0.004, -0.0150, z - 0.0045), (x + 0.004, 0.0042, z + 0.0070), "plastic-white", 0.0010))
        box(f"light-bar-{'left' if s < 0 else 'right'}", (a + 0.0085, -0.0115, z - 0.0030), (b - 0.0085, 0.0008, z + 0.0050), "bulb-warm", 0.0014, role="light")
        lo, hi = (-0.440, -0.0225) if s < 0 else (0.0225, 0.235); pane(f"lid-strip-{'left' if s < 0 else 'right'}", [(lo, 0.1320, z), (hi, 0.1320, z), (hi, 0.2120, z), (lo, 0.2120, z)])
    fuse("lid-fittings", parts); fuse("lid-edges", edges)


def lamp(name, x):
    """Black dome on a flat arm that is clamped to the back rim."""
    y0, top, front = 0.2235, 1.4500, 0.030; path = corner_path([(x, y0, 1.212), (x, y0, top), (x, front - 0.012, top)], 0.040, 8); p = [ribbon("arm", path, 0.0165, 0.0085, BLACK, role="dynamic", bevel=0.0016)]
    p += [box("clamp", (x - 0.016, 0.2060, Z1 + 0.0004), (x + 0.016, 0.2335, Z1 + 0.0085), BLACK, 0.002, role="dynamic"), rod("knob", [(x, front, top + 0.0045), (x, front, top - 0.010), (x, front, top - 0.030)], [0.0052, 0.0036, 0.0036], BLACK, 12)]
    k = top - 0.026; shade = turned("shade", [(0.0060, k + 0.0015), (0.0105, k), (0.0125, k - 0.003), (0.0215, k - 0.0065), (0.0330, k - 0.0135), (0.0420, k - 0.0235), (0.0468, k - 0.0355), (0.0480, k - 0.0440), (0.0478, k - 0.0455), (0.0462, k - 0.0455), (0.0452, k - 0.0355), (0.0405, k - 0.0250), (0.0320, k - 0.0160), (0.0100, k - 0.0100)], "enamel-black", 40, role="dynamic", angle=45); place(shade, (x, front, 0)); p.append(shade); fuse(name, p)
    b = lathe(name + "-bulb", [(0.0430, k - 0.0300), (0.0425, k - 0.0375), (0.0300, k - 0.0405), (0, k - 0.0415)], "bulb-warm", segments=28, role="light"); place(b, (x, front, 0))


def gravel():
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); nx, ny = 72, 26; X, Y = 0.5955, 0.2145; V = [[bm.verts.new((-X + 2 * X * i / nx, -Y + 2 * Y * j / ny, ground(-X + 2 * X * i / nx, -Y + 2 * Y * j / ny))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    rim = [V[0][i] for i in range(nx + 1)], [V[j][nx] for j in range(ny + 1)], [V[j][0] for j in range(ny, -1, -1)]
    for r in rim:                                          # the layers seen through the front and the sides
        low = [bm.verts.new((v.co.x, v.co.y, Z0 + 0.0135)) for v in r]; mid = [bm.verts.new((v.co.x, v.co.y, (v.co.z + Z0 + 0.0135) / 2)) for v in r]
        top = [bm.verts.new(v.co) for v in r]
        for i in range(len(r) - 1): bm.faces.new((low[i], low[i + 1], mid[i + 1], mid[i])); bm.faces.new((mid[i], mid[i + 1], top[i + 1], top[i]))
    for f in bm.faces:
        f.normal_update()
        for l in f.loops: c = l.vert.co; l[uv].uv = ((c.x + (c.y if abs(f.normal.x) > 0.5 else 0)) / 0.2, (c.y if f.normal.z > 0.5 else c.z + 0.07) / 0.2)
    bed = finish("bed-gravel", bm, "gravel-river-tan", "shell", 60, hard=False, fix=False); r = random.Random(3); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    for k in range(420):                                   # loose pebbles on top, so that the surface is not smooth
        front = k < 130; x, y = r.uniform(-0.588, 0.588), (-0.2145 + 0.05 * r.random() ** 2) if front else r.uniform(-0.205, 0.205); s = r.choice((0.0022, 0.0026, 0.0032, 0.0042)); n0 = len(bm.verts); q = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); du, dv = r.random(), r.random(); M = Matrix.Rotation(r.uniform(0, 6.28), 3, Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()); k3 = Vector((r.uniform(0.8, 1.35), r.uniform(0.7, 1.1), r.uniform(0.55, 0.85))) * s; c = Vector((x, max(y, -0.2145 + s * 1.3), 0)); c.z = ground(c.x, c.y) + s * 0.25
        for v in q["verts"]: p = v.co * r.uniform(0.85, 1.12); p = Vector((p.x * k3.x, p.y * k3.y, p.z * k3.z)); w = M @ p; w.z *= 0.8; v.co = c + w
        for f in {f for v in q["verts"] for f in v.link_faces}:
            for l in f.loops: l[uv].uv = (du + (l.vert.co.x - c.x) / 0.2, dv + (l.vert.co.y - c.y) / 0.2 + (l.vert.co.z - c.z) / 0.25)
    fuse("gravel", [bed, finish("pebbles", bm, "gravel-river-tan", "shell", 80, hard=False)])


SWORD = lambda t: math.sin(math.pi * min(1, max(t, 0) ** 0.80)) ** 0.85 if 0 < t < 1 else 0.0
ROUND = lambda t: math.sqrt(max(0, 1 - (2 * t - 1) ** 2)) if 0 < t < 1 else 0.0
SLIM = lambda t: min(1, 5 * t + 0.25) * min(1, (1 - t) * 2.6) ** 0.8 if t < 1 else 0.0
HEART = lambda t: min(1, (0.62 + 2.4 * t)) * math.sqrt(max(0, 1 - t ** 1.7)) if t < 1 else 0.0


def arc(at, way, length, lean0, lean1, steps):
    """Points along a leaf that starts at an angle from upright and bends over. way: compass direction in radians."""
    p, out = Vector(at), [Vector(at)]; d = Vector((math.cos(way), math.sin(way), 0))
    for i in range(steps): a = lean0 + (lean1 - lean0) * (i + 0.5) / steps; p = p + (d * math.sin(a) + Vector((0, 0, math.cos(a)))) * length / steps; out.append(p)
    return out


def inside(P):
    """Keeps leaves between the panes and under the surface."""
    return [Vector((max(-0.588, min(0.588, p.x)), max(-0.207, min(0.207, p.y)), min(p.z, WATER - 0.004))) for p in P]


def sword(L, x, y, n, tall, wide, cells, seed, lean=(0.12, 0.75), blade=0.55, wave=0.05, ways=None, nx=2, shape=SWORD):
    """A rosette: every leaf stands on its own stalk."""
    r = random.Random(seed); z = ground(x, y) - 0.004
    for i in range(n):
        a = (ways[i % len(ways)] + r.uniform(-0.2, 0.2)) if ways else i * 2.39996 + r.uniform(-0.3, 0.3); f = (i + 0.5) / n; H = tall * (1.05 - 0.45 * f) * r.uniform(0.85, 1.1); l0 = lean[0] + (lean[1] - lean[0]) * f; P = inside(arc((x + 0.006 * math.cos(a), y + 0.006 * math.sin(a), z), a, H, l0 * 0.5, l0 * 1.5 + r.uniform(0, 0.25), 8)); k = max(1, round(8 * (1 - blade)))
        L.stalk(P[:k + 1], 0.0015, 0.0011, 4, cells[i % len(cells)]); up = Vector((-math.cos(a), -math.sin(a), 0.35)); L.leaf(P[k:], wide * r.uniform(0.85, 1.12), shape, cells[i % len(cells)], up, nx, r.uniform(0.15, 0.35), wave * r.uniform(0.5, 1.3), r.uniform(1.6, 2.6), seed=seed * 9 + i, twist=r.uniform(-0.5, 0.5))


def stem_plant(L):
    """The tall plant in the middle: one stem up to the surface, broad floating-type leaves and long pale ones along it."""
    x, y = 0.045, 0.000; z = ground(x, y); S = bend([(x, y, z - 0.005), (x - 0.004, y, z + 0.08), (x - 0.012, y + 0.004, z + 0.17), (x - 0.020, y, z + 0.26), (x - 0.034, y - 0.004, WATER - 0.012)], 6); L.stalk(S, 0.0019, 0.0013, 5, 2); r = random.Random(12)
    for t, way, len_, w, cell, kind, out in ((0.10, 2.9, 0.075, 0.017, 2, SWORD, 0.9), (0.22, 0.4, 0.060, 0.016, 4, SWORD, 0.7), (0.34, 3.6, 0.095, 0.020, 2, SWORD, 0.35), (0.42, 0.2, 0.105, 0.021, 4, SWORD, 0.4), (0.52, 5.4, 0.090, 0.022, 2, SWORD, 0.45), (0.60, 2.4, 0.105, 0.024, 4, SWORD, 0.5), (0.68, 0.7, 0.100, 0.021, 2, SWORD, 0.55), (0.80, 4.0, 0.085, 0.022, 2, SWORD, 0.7), (0.90, 1.0, 0.080, 0.020, 4, SWORD, 0.95), (0.95, 3.3, 0.070, 0.022, 2, SWORD, 1.1)):
        p = S[round(t * (len(S) - 1))]; P = inside(arc(p, way, len_, out * 0.7, out * 1.9, 8)); L.leaf(P, w, kind, cell, (-math.cos(way), -math.sin(way), 0.4), 2, 0.25, 0.07, 1.8, seed=int(t * 50), twist=r.uniform(-0.7, 0.7))
    for t, way, reach, rise, w, cell in ((0.30, 3.35, 0.030, 0.055, 0.036, 1), (0.46, -0.15, 0.062, 0.020, 0.040, 3), (0.50, 0.30, 0.030, 0.045, 0.033, 1), (0.40, 3.0, 0.120, 0.170, 0.052, 1), (0.36, 3.1, 0.185, 0.150, 0.042, 1), (0.56, 2.7, 0.070, 0.090, 0.044, 3), (0.62, 0.5, 0.075, 0.125, 0.038, 1), (0.28, 5.0, 0.055, 0.075, 0.034, 3)):
        p = S[round(t * (len(S) - 1))]; d = Vector((math.cos(way), math.sin(way), 0)); e = p + d * reach + Vector((0, 0, rise)); L.stalk(inside(bend([p, p + d * reach * 0.35 + Vector((0, 0, rise * 0.60)), e], 5)), 0.0012, 0.0009, 4, cell); n = d.cross(Vector((0, 0, 1))); g = (d * 0.95 + Vector((0, 0, -0.30)) + n * r.uniform(-0.5, 0.5)).normalized()
        L.leaf(inside([e + g * w * (i / 7 - 0.12) + Vector((0, 0, -0.0035 * (i / 7) ** 2)) for i in range(8)]), w * 1.02, HEART, cell, (d.x * 0.25, d.y * 0.25 - 0.45, 1), 3, 0.10, 0.045, 1.6, seed=int(t * 90))


def sprig(L, x, y, seed, height, lean):
    """A thin stem with small leaves in pairs."""
    r = random.Random(seed); z = ground(x, y); S = inside(bend([(x, y, z - 0.004), (x + lean * 0.25, y, z + height * 0.35), (x + lean * 0.75, y + 0.01, z + height * 0.7), (x + lean, y + 0.01, z + height)], 5)); L.stalk(S, 0.0011, 0.0007, 4, 4)
    for i in range(2, len(S)):
        for s in (0, 1): a = i * 1.4 + s * math.pi; L.leaf(inside(arc(S[i], a, r.uniform(0.016, 0.024), 0.8, 1.5, 3)), 0.0065, SLIM, 4, (0, 0, 1), 1, 0.2, seed=i)


def moss(L, spots, seed):
    r = random.Random(seed)
    for p, spread, n, size in spots:
        for i in range(n):
            a, e = r.uniform(0, 6.28), r.uniform(-0.3, 1.0); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); q = Vector(p) + Vector((d.x * spread[0], d.y * spread[1], d.z * spread[2])) * r.uniform(0.55, 1.0); L.leaf(inside([q, q + d * size * 0.5 + Vector((0, 0, size * 0.15)), q + d * size + Vector((0, 0, size * 0.05))]), size * 0.22, SLIM, r.choice((3, 5, 5)), (0, 0, 1), 1, 0.1, thick=0.0002, seed=i)


def wood(points, radii, seed):
    """A gnarled branch."""
    P = bend(points, 7); n = len(P); R = [(radii[0] + (radii[-1] - radii[0]) * i / (n - 1)) * min(1, 0.22 + (n - 1 - i) * 0.40) for i in range(n)]; o = rod("branch", P, R, "driftwood-dark", 14, role="shell"); me = o.data; su, sv = 0.12, 0.12; uv = me.uv_layers.active or me.uv_layers.new(name="UVMap"); run = [0.0]
    for a, b in zip(P, P[1:]): run.append(run[-1] + (b - a).length)
    for p in me.polygons:
        base = min(me.loops[l].vertex_index % 14 for l in p.loop_indices); wrap = 13 in [me.loops[l].vertex_index % 14 for l in p.loop_indices] and base == 0
        for l in p.loop_indices: v = me.loops[l].vertex_index; k, i = v % 14, v // 14; k = 14 if wrap and k == 0 else k; uv.data[l].uv = (run[i] / su + seed * 0.31, k / 14 * 2 * math.pi * R[i] / sv + seed * 0.17)
    for v in me.vertices:
        c = P[v.index // 14]; d = v.co - c; k = v.index // 14 / n; v.co = c + d * (1 + 0.42 * noise.noise(Vector((v.co.x * 22, v.co.y * 22, v.co.z * 22 + seed))) + 0.22 * noise.noise(Vector((v.co.x * 60, v.co.y * 60, v.co.z * 60 + seed))))
    smooth(o, 80); return o


def hardscape():
    g = ground; w = [wood([(0.13, 0.13, g(0.13, 0.13) - 0.01), (0.20, 0.11, 0.885), (0.28, 0.12, 0.930), (0.36, 0.14, 1.000), (0.40, 0.15, 1.070)], (0.040, 0.013), 1), wood([(0.50, 0.12, g(0.5, 0.12) - 0.012), (0.42, 0.10, 0.880), (0.33, 0.115, 0.915), (0.25, 0.13, 0.960), (0.20, 0.12, 1.020)], (0.030, 0.010), 2), wood([(0.32, 0.12, 0.935), (0.30, 0.10, 1.00), (0.315, 0.11, 1.075), (0.295, 0.125, 1.125)], (0.020, 0.007), 3), wood([(0.42, 0.10, 0.885), (0.48, 0.09, 0.915), (0.535, 0.10, 0.955)], (0.014, 0.006), 4), wood([(0.18, 0.115, 0.870), (0.13, 0.085, 0.895), (0.09, 0.09, 0.930)], (0.014, 0.005), 5)]
    fuse("driftwood", w); K = "stone-dark"; s = []
    for x, y, a, seed, d, lift, spin in ((-0.045, 0.135, (0.165, 0.110, 0.105), 4, 3, 0.022, 0.2), (0.115, 0.150, (0.100, 0.080, 0.070), 9, 2, 0.014, 1.0), (-0.170, -0.120, (0.044, 0.030, 0.030), 5, 2, 0.009, 0.4), (-0.140, -0.142, (0.022, 0.018, 0.016), 14, 2, 0.004, 0.0), (0.160, -0.125, (0.062, 0.032, 0.030), 6, 2, 0.008, -0.2), (0.200, -0.105, (0.024, 0.020, 0.018), 15, 2, 0.004, 0.9), (0.520, 0.060, (0.070, 0.060, 0.050), 8, 2, 0.010, 0.6), (-0.330, 0.100, (0.115, 0.090, 0.125), 11, 3, 0.036, 0.3), (-0.275, 0.050, (0.060, 0.050, 0.040), 12, 2, 0.010, 0.1)): s.append(stone("stone", (x, y, g(x, y) + lift), a, K, seed, d, 0.30 if d == 2 else 0.55, "shell", spin))
    fuse("stones", s); stone("pebble-tan", (-0.405, -0.020, g(-0.405, -0.02) + 0.012), (0.034, 0.028, 0.036), "gravel-river-tan", 21, 2, 0.12)
    t = [rod("tube", [(-0.455, 0.196, 1.225), (-0.455, 0.196, 0.900)], 0.0078, "plastic-silver-gray", 14, role="dynamic"), turned("strainer", [(0, 0.852), (0.0100, 0.853), (0.0112, 0.858), (0.0112, 0.895), (0.0098, 0.902), (0.0080, 0.903)], "plastic-black-satin", 18, role="dynamic")]; place(t[1], (-0.455, 0.196, 0)); fuse("filter-tube", t)


def fish_mesh(name, length, row):
    """Head toward -Y. A deep little body with fins, seen in the picture `fish-silver`."""
    H = [(0.0, 0.010, 0.55), (0.03, 0.050, 0.55), (0.09, 0.095, 0.56), (0.18, 0.140, 0.55), (0.30, 0.165, 0.54), (0.42, 0.158, 0.54), (0.55, 0.122, 0.55), (0.68, 0.078, 0.56), (0.78, 0.048, 0.565), (0.84, 0.042, 0.565)]      # along, half height, middle
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = length; at = lambda s, x, h: Vector((x * L, (s - 0.42) * L, (h - 0.55) * L)); rings = []; sides = 10
    tex = lambda s, h: (0.02 + s * 0.98, (0.5 if row == 0 else 0.0) + 0.5 * max(0.02, min(0.98, 0.5 + (h - 0.55) * 2.6)))
    for s, hh, m in H: rings.append([(bm.verts.new(at(s, math.sin(a) * hh * 0.46 * (1 - 0.25 * max(0, -math.cos(a))), m - math.cos(a) * hh)), tex(s, m - math.cos(a) * hh)) for a in (2 * math.pi * k / sides for k in range(sides))])
    def face(q):
        f = bm.faces.new([v for v, _ in q]); f.smooth = True
        for l, (_, t) in zip(f.loops, q): l[uv].uv = t
    for a, b in zip(rings, rings[1:]):
        for k in range(sides): face([a[k], b[k], b[(k + 1) % sides], a[(k + 1) % sides]])
    face(rings[0]); face(rings[-1][::-1])
    def fin(pts, x=0.0, slope=0.0):                         # thin, two-sided, in the plane of the body or standing out from it
        for flip in (0, 1):
            q = [(bm.verts.new(at(s, x + slope * (s - pts[0][0]) + (0.0015 if flip else -0.0015), h)), (0.90 + 0.09 * (s % 0.2) / 0.2, tex(s, h)[1])) for s, h in pts]; face(q if flip else q[::-1])
    fin([(0.82, 0.60), (0.88, 0.64), (0.96, 0.75), (1.0, 0.77), (0.95, 0.64), (0.925, 0.565)]); fin([(0.82, 0.53), (0.925, 0.565), (0.95, 0.49), (1.0, 0.36), (0.96, 0.38), (0.88, 0.49)])
    fin([(0.36, 0.69), (0.42, 0.82), (0.47, 0.83), (0.53, 0.74), (0.55, 0.66)]); fin([(0.52, 0.44), (0.72, 0.50), (0.74, 0.46), (0.62, 0.38), (0.55, 0.32)]); fin([(0.34, 0.395), (0.44, 0.40), (0.46, 0.32), (0.42, 0.29)])
    for s in (-1, 1): fin([(0.23, 0.50), (0.27, 0.46), (0.36, 0.41), (0.37, 0.45), (0.30, 0.505)], s * 0.066, s * 0.28)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(material("fish-silver")); me.set_sharp_from_angle(angle=math.radians(60)); return me


def fishes():
    M = [fish_mesh("fish-a", 0.046, 0), fish_mesh("fish-b", 0.037, 1), fish_mesh("fish-c", 0.052, 0)]
    where = [(-0.280, -0.02, 0.985, 95, 0), (-0.055, -0.05, 0.995, 80, 2), (-0.235, 0.09, 1.035, -70, 1), (0.150, -0.02, 0.985, 60, 0), (0.135, 0.02, 0.925, -100, 1), (0.165, -0.06, 0.895, 105, 1), (0.330, -0.05, 0.890, -80, 0), (0.505, 0.02, 1.050, 70, 0), (0.470, -0.08, 1.000, -110, 1), (0.545, -0.03, 1.105, -60, 1), (0.430, 0.00, 1.115, 100, 2), (-0.420, 0.04, 1.075, -95, 0), (0.020, 0.10, 1.090, 85, 1)]
    for i, (x, y, z, turn, k) in enumerate(where): o = bpy.data.objects.new(f"fish-{i + 1:02d}", M[k]); bpy.context.scene.collection.objects.link(o); o["role"] = "dynamic"; o.location = (x, y, z); o.rotation_euler = (math.radians((i * 37 % 13) - 6), 0, math.radians(turn))


def above():
    """Plants that stand with their feet in the water at the back and grow out over the lid."""
    for name, x, y, stems, seed in (("plant-back-left", -0.535, 0.176, ((0.075, -0.02, 0.060, 6), (0.02, -0.07, 0.075, 6), (-0.015, -0.03, 0.040, 5), (0.045, 0.005, 0.110, 6)), 5), ("plant-back-right", 0.315, 0.170, ((-0.040, -0.03, 0.085, 5), (0.085, -0.04, 0.060, 5), (0.03, 0.01, 0.140, 5)), 8)):
        L = Leaves(6); r = random.Random(seed)
        for dx, dy, h, n in stems:
            S = bend([(x + dx * 0.1, y, 1.05), (x + dx * 0.12, y, 1.20), (x + dx * 0.45, y + dy * 0.4, 1.24 + h * 0.45), (x + dx, y + dy, 1.24 + h)], 5); L.stalk(S, 0.0026, 0.0014, 6, 1)
            for i in range(n):
                p = S[round((0.62 + 0.38 * i / (n - 1)) * (len(S) - 1))]; a = i * 2.2 + r.uniform(-0.4, 0.4); length = r.uniform(0.110, 0.170) * (0.75 + 0.25 * i / n); room = min((x + 0.655 if x < 0 else 0.9), 0.9)
                if math.cos(a) < 0 and x < 0 and length * -math.cos(a) > 0.07: a = math.pi - a
                if math.sin(a) > 0.35: a = -a
                P = arc(p, a, length, 0.35 + r.uniform(0, 0.3), 1.45 + r.uniform(0, 0.75), 7); P = [Vector((max(-0.634, q.x), min(q.y, 0.262), max(q.z, 1.2475))) for q in P]; L.leaf(P, r.uniform(0.019, 0.028), SWORD, r.choice((3, 1, 5, 3)), (-math.cos(a), -math.sin(a), 0.5), 2, 0.30, 0.02, 1.2, seed=i + seed)
        for i in range(16): a = i * 2.4; q = Vector((x + 0.012 * math.cos(a), y - 0.006 + 0.008 * math.sin(a), 1.10)); e = Vector((x + 0.05 * math.cos(a), min(0.205, y + 0.04 * math.sin(a)), r.uniform(0.99, 1.05))); L.stalk(bend([q, (q + e) / 2 + Vector((0.012 * math.cos(a), 0, 0.012)), e], 3), 0.0007, 0.0004, 3, 4)
        L.done(name, "leaf-aquatic")


def plants():
    def one(name, f): L = Leaves(6); f(L); L.done(name, "leaf-aquatic")
    one("plant-sword-left", lambda L: (sword(L, -0.500, -0.090, 22, 0.225, 0.037, (0, 2, 0, 2, 1), 1, (0.08, 0.70), 0.50), sword(L, -0.445, -0.125, 13, 0.155, 0.031, (2, 0, 2), 2, (0.12, 0.9), 0.55), sword(L, -0.545, 0.010, 10, 0.235, 0.032, (1, 0), 3, (0.08, 0.6), 0.45)))
    one("plant-sword-tall-leaf", lambda L: sword(L, -0.395, 0.000, 4, 0.265, 0.024, (0, 4), 4, (0.25, 0.6), 0.45, ways=(0.4, 0.0, 2.6, 1.2)))
    one("plant-sword-small", lambda L: sword(L, -0.205, 0.015, 9, 0.215, 0.022, (2, 0, 4), 5, (0.12, 0.85), 0.60, 0.09)); one("plant-stem", stem_plant)
    one("plant-sprigs", lambda L: (sprig(L, -0.040, 0.040, 6, 0.115, -0.060), sprig(L, -0.080, 0.070, 7, 0.150, 0.050), sprig(L, 0.110, 0.060, 8, 0.10, 0.03), sprig(L, 0.480, 0.080, 9, 0.16, -0.02)))
    one("plant-fern-right", lambda L: (sword(L, 0.360, -0.075, 14, 0.150, 0.0185, (1, 0, 2, 1), 10, (0.10, 0.80), 0.78, 0.06, shape=SLIM), sword(L, 0.425, -0.060, 14, 0.090, 0.0135, (0, 1, 4), 11, (0.2, 1.0), 0.72, 0.05, shape=SLIM), sword(L, 0.490, -0.085, 7, 0.065, 0.020, (1, 3), 12, (0.3, 1.1), 0.45, 0.04)))
    one("plant-grass-back", lambda L: (sword(L, -0.490, 0.150, 12, 0.330, 0.0085, (3, 5, 1), 13, (0.03, 0.22), 0.97, 0.10, nx=1, shape=SLIM), sword(L, -0.130, 0.170, 9, 0.300, 0.0080, (5, 3), 14, (0.03, 0.25), 0.97, 0.10, nx=1, shape=SLIM), sword(L, 0.555, 0.150, 9, 0.290, 0.0080, (3, 5), 15, (0.03, 0.20), 0.97, 0.10, nx=1, shape=SLIM)))
    one("plant-wood-fern", lambda L: (moss(L, (((0.225, 0.112, 0.925), (0.055, 0.045, 0.030), 120, 0.018), ((0.330, 0.112, 0.965), (0.050, 0.040, 0.035), 120, 0.018), ((0.300, 0.112, 1.060), (0.030, 0.028, 0.035), 80, 0.017), ((-0.045, 0.105, 0.885), (0.060, 0.040, 0.025), 70, 0.016)), 3), [L.leaf(inside(arc((0.24 + 0.022 * i, 0.095 + 0.01 * (i % 3), 0.915 + 0.013 * i + 0.01 * (i % 2)), -1.6 + 0.9 * math.sin(i * 2.1), 0.075 + 0.02 * (i % 3), 0.3, 1.5, 7)), 0.015, SLIM, (5, 3)[i % 2], (0, 0, 1), 2, 0.2, 0.05, 1.7, seed=i) for i in range(9)]))


def build():
    stand(); tank(); lid(); lamp("lamp-left", -0.305); lamp("lamp-right", 0.325); gravel(); hardscape(); plants(); above(); fishes()
