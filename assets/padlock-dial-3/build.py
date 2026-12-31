"""A small black padlock with three number wheels, on a staple of its own in front of the slide bolt of the shed. Our own design: it belongs to a game and to no real lock.
The origin is the hole of the staple. Parts for web/src/engine/lock.ts: wheel-1..3 turn around x (36 degrees per number, 0 is in front at rest), shackle lifts and swings around its left leg, bolt slides to -x."""
from famkit import *
BLACK, STEEL = "metal-black-powder", "steel-brushed"
TOP, LOW, ZW, R = -0.0300, -0.0820, -0.0560, 0.0125             # top and underside of the body, axis and radius of the wheels


def wheel(k):
    """Ten flat faces, each with its own number, and a groove on both sides. The number in front stands upright."""
    x = (k - 2) * 0.0100; V, F, T = [], [], []; a = math.pi / 10; me = bpy.data.meshes.new("wheel")
    for i in range(10):
        m = 2 * math.pi * i / 10; ring = lambda t, r: (-r * math.cos(t), r * math.sin(t))
        for t0, t1, r0, r1, v0, v1 in ((m - a, m - a * 0.86, R - 0.0007, R, 0.0, 0.08), (m - a * 0.86, m + a * 0.86, R, R, 0.08, 0.92), (m + a * 0.86, m + a, R, R - 0.0007, 0.92, 1.0)):
            (y0, z0), (y1, z1) = ring(t0, r0), ring(t1, r1); n = len(V); V += [(x - 0.0044, y0, z0), (x + 0.0044, y0, z0), (x + 0.0044, y1, z1), (x - 0.0044, y1, z1)]; F.append((n, n + 1, n + 2, n + 3)); T += [((i + u) / 10, v) for u, v in ((0.02, v0), (0.98, v0), (0.98, v1), (0.02, v1))]
    for s in (-1, 1): n = len(V); V += [(x + s * 0.0044, y, z) for _, y, z in V[:120:4]]; F.append(tuple(range(n, n + 30))[::s]); T += [(0.002, 0.02)] * 30      # the two flat sides, plain black
    me.from_pydata([(a_, b, c) for a_, b, c in V], [], F); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: uv.data[l.index].uv = T[l.vertex_index]
    o = add(f"wheel-{k}", me, "digits-lock", role="dynamic"); smooth(o, 20); o.location = (0, 0, ZW); return o


def build():
    B = lambda n, a, b, bev=0.0016, m=BLACK: box(n, a, b, m, bev, role="dynamic"); d = 0.0110; w = 0.0215; s = 0.0154; h = 0.0092
    P = [B("top", (-w, -d, ZW + h), (w, d, TOP), 0.004), B("low", (-w, -d, LOW), (w, d, ZW - h), 0.004), B("left", (-w, -d, LOW + 0.006), (-s, d, TOP - 0.006)), B("right", (s, -d, LOW + 0.006), (w, d, TOP - 0.006)), B("core", (-s, -0.0080, ZW - h - 0.001), (s, 0.0080, ZW + h + 0.001), 0)]
    P += [B("mark", (-s - 0.0042, -d - 0.0004, ZW - 0.0006), (-s - 0.0010, -d + 0.001, ZW + 0.0006), 0, "enamel-cream-yellow"), B("collar", (-0.0165, -0.005, TOP - 0.001), (-0.0065, 0.005, TOP + 0.0022), 0.001, STEEL), B("collar", (0.0065, -0.005, TOP - 0.001), (0.0165, 0.005, TOP + 0.0022), 0.001, STEEL)]; fuse("body", P)["role"] = "dynamic"
    for k in (1, 2, 3): wheel(k)
    g, r = 0.0115, 0.0028; arch = [(g * -math.cos(t), 0, -g + g * math.sin(t)) for t in (math.pi * i / 12 for i in range(13))]; q = rod("shackle", [(-g, 0, TOP - 0.018), *arch, (g, 0, TOP - 0.006)], r, STEEL, segments=12, role="dynamic"); q.data.transform(Matrix.Translation((g, 0, 0))); q.location = (-g, 0, 0)
    y = 0.0135; ring = [(0, -0.0002 + 0.0068 * math.cos(t), 0.0068 * math.sin(t)) for t in (math.radians(40 + 280 * i / 16) for i in range(17))]       # the staple reaches forward from the plate of the slide bolt, which lies 20 mm behind the hole
    fuse("staple", [rod("ring", [(0, 0.0205, 0.0044), *ring, (0, 0.0205, -0.0044)], 0.0019, BLACK, segments=8, role="dynamic")])["role"] = "dynamic"
    q = rod("bolt", [(-0.012, 0, 0), (0.046, 0, 0)], 0.0056, BLACK, segments=12, role="dynamic"); q.location = (0, y, 0)
