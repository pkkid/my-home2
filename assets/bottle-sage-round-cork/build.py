"""A round flat bottle in sage green glaze, stopped with a cork, with jute twine tied around its neck and down over its shoulders."""
from bl.common import *
from famkit import *
RX, RY, H = 0.064, 0.040, 0.142                                # half width, half depth, height of the body


def body(t):
    """Half width and half depth at t of the body's height: a circle that stands on a flat foot."""
    z = -0.90 + 1.88 * t; w = math.sqrt(max(0.0, 1 - z * z)); return max(RX * w, 0.0135), max(RY * w ** 0.85, 0.0135)


def build():
    n = 40; rings = []; hs = [0, 0.012, 0.03] + [0.03 + 0.97 * i / 22 for i in range(1, 23)]
    for i, t in enumerate(hs): a, b = body(t); k = 0.94 if i == 0 else 1; rings.append([(a * k * math.cos(q), b * k * math.sin(q), 0.0005 + H * t) for q in (2 * math.pi * j / n for j in range(n))])
    for z, r in ((H + 0.004, 0.0128), (H + 0.012, 0.0126), (H + 0.018, 0.0136), (H + 0.0215, 0.0148), (H + 0.0235, 0.0142), (H + 0.0238, 0.0125)): rings.append([(r * math.cos(q), r * math.sin(q), z) for q in (2 * math.pi * j / n for j in range(n))])
    V = [p for r in rings for p in r]; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple((len(rings) - 1) * n + j for j in range(n))]
    me = bpy.data.meshes.new("bottle"); me.from_pydata(V, [], F); o = add("bottle", me, "glaze-sage-green", role="dynamic"); uv = me.uv_layers.new(name="UVMap")
    for f in me.polygons:                                      # the glaze runs around the bottle three times its picture, so that no seam shows
        a0 = math.atan2(f.center.y / RY, f.center.x / RX)
        for l in f.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; q = math.atan2(c.y / RY, c.x / RX); q = a0 + (q - a0 + math.pi) % (2 * math.pi) - math.pi; uv.data[l].uv = (q / (2 * math.pi) * 3, c.z / 0.12)
    smooth(o, 50); top = H + 0.0236
    turned("cork", [(0.0112, top - 0.004), (0.0116, top), (0.0132, top + 0.016), (0.0130, top + 0.0175), (0.0118, top + 0.0185), (0, top + 0.0187)], "cork-natural", segments=24, angle=40, role="dynamic")
    parts = []; r = random.Random(4)
    for k in range(4): z = H + 0.0055 + 0.0021 * k; parts.append(rod("wrap", [((0.0128 + 0.0010) * math.cos(q), (0.0128 + 0.0010) * math.sin(q), z + 0.0005 * math.sin(q * 2 + k)) for q in (2 * math.pi * i / 20 for i in range(20))], 0.00115, "rope-jute", 5, role="dynamic", closed=True))
    for k, (x, e) in enumerate(((-0.030, 0.0), (-0.021, 0.006), (-0.012, -0.004), (-0.036, 0.008))):       # strands that run over the front, under the foot's edge, and up the back
        P = []
        for i in range(25):
            t = i / 24; z = H * (1.02 - 0.99 * t); a, b = body(z / H); bow = math.sin(math.pi * min(1, t * 1.15)); xx = x * (0.30 + 0.95 * bow) * (1 if t < 0.9 else 1.0) + e * math.sin(3 * t); xx = max(-a * 0.97, min(a * 0.97, xx)); y = -b * math.sqrt(max(0, 1 - (xx / a) ** 2)) - 0.0011; P.append((xx, y, z))
        parts.append(rod("strand", P, 0.00105, "rope-jute", 5, role="dynamic"))
    k0 = Vector((-0.004, -0.0150, H + 0.0085)); parts.append(ball(k0, 0.0032, None, "rope-jute", 10, 6, (1.2, 0.8, 0.9)))
    for s, L in ((1, 0.040), (-1, 0.030)):                      # two loose ends hang from the knot
        P = [k0 + Vector((s * 0.002, -0.001, 0)), k0 + Vector((s * 0.010, -0.007, 0.002)), k0 + Vector((s * 0.016, -0.011, -L * 0.45)), k0 + Vector((s * 0.013, -0.0165 - 0.2 * L, -L))]; parts.append(rod("end", smooth_line(P, 5), 0.00105, "rope-jute", 5, role="dynamic"))
    fuse("twine", parts)
