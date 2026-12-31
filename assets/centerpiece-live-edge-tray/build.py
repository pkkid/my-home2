"""A long live-edge board, waisted near one end where it flares into a fishtail, with a black bar handle across each end and a cane basket of bananas. In the video a holiday plant stands on the free part."""
from bl.common import *
from tablekit import *


def basket(cx, z, R=0.105, H=0.088, base=0.050):
    """Slanting pairs of canes rise from a coiled foot and are held by a twisted rim."""
    parts = []; m = "rattan-gold"; prof = lambda t: base + (R - base) * (0.72 * t + 0.28 * t ** 2.2) + 0.010 * math.sin(math.pi * t); n = 26
    for k in range(2): parts.append(rod("coil", [(cx + (base - 0.001 + 0.002 * k) * math.cos(a), (base - 0.001 + 0.002 * k) * math.sin(a), z + 0.0038 + 0.0068 * k) for a in (2 * math.pi * i / 36 for i in range(36))], 0.0040, m, 8, closed=True, role="dynamic", seed=k))
    for r0 in (0.012, 0.022, 0.032, 0.042): parts.append(rod("floor", [(cx + r0 * math.cos(a), r0 * math.sin(a), z + 0.0060) for a in (2 * math.pi * i / 24 for i in range(24))], 0.0050, m, 6, closed=True, role="dynamic", seed=int(r0 * 1e3)))
    for i in range(n):
        r = random.Random(i); a0 = 2 * math.pi * i / n + r.uniform(-0.03, 0.03); twist = 1.05 + r.uniform(-0.06, 0.06)
        for d in (0, 0.062): parts.append(rod("rib", [(cx + (prof(t) + (0.0012 if d else 0)) * math.cos(a0 + d + twist * t), (prof(t) + (0.0012 if d else 0)) * math.sin(a0 + d + twist * t), z + 0.010 + (H - 0.012) * t ** 1.05) for t in (j / 8 for j in range(9))], 0.0026, m, 6, caps=False, role="dynamic", seed=i * 2 + (d > 0)))
    for s in range(3): parts.append(rod("rim", [(cx + (R + 0.0046 * math.cos(18 * a + s * 2.094)) * math.cos(a), (R + 0.0046 * math.cos(18 * a + s * 2.094)) * math.sin(a), z + H + 0.0046 * math.sin(18 * a + s * 2.094)) for a in (2 * math.pi * i / 144 for i in range(144))], 0.0042, m, 6, closed=True, role="dynamic", seed=40 + s))
    o = fuse("basket", parts); o["role"] = "dynamic"


def banana(crown, tip, lift, side, fat, seed):
    """An arc from the crown to the tip, five blunt ridges, a narrow neck, and a dark blossom end. Its texture runs its whole length."""
    r = random.Random(seed); a, b = Vector(crown), Vector(tip); m = (a + b) / 2 + Vector((0, side, lift)); n = 22; seg = 15; P = [a * (1 - t) ** 2 + m * 2 * t * (1 - t) + b * t * t for t in (i / n for i in range(n + 1))]; rad = []
    key = [(0, 0.0052), (0.05, 0.0050), (0.12, 0.0062), (0.20, 0.0110), (0.32, 0.0158), (0.5, 0.0176), (0.68, 0.0170), (0.82, 0.0136), (0.91, 0.0085), (0.955, 0.0050), (0.985, 0.0042), (1, 0.0030)]
    for i in range(n + 1): t = i / n; k = next(j for j in range(len(key) - 1) if key[j][0] <= t <= key[j + 1][0]); u = (t - key[k][0]) / (key[k + 1][0] - key[k][0]); u = u * u * (3 - 2 * u); rad.append((key[k][1] * (1 - u) + key[k + 1][1] * u) * fat)
    ref = Vector((0, 1, 0)); rings = []; ph = r.uniform(0, 6.28)
    for i, p in enumerate(P):
        d = (P[min(i + 1, n)] - P[max(i - 1, 0)]).normalized(); x = (ref - d * ref.dot(d)).normalized(); y = d.cross(x); rings.append([p + (x * math.cos(q) + y * math.sin(q)) * rad[i] * (1 + 0.045 * math.cos(5 * (q - ph))) for q in (2 * math.pi * k / seg for k in range(seg))])
    o = loft("banana", rings, "banana-skin", hard=False, angle=80, role="dynamic"); uv = o.data.uv_layers["UVMap"]; row = seed % 4; vs = {tuple(round(c, 6) for c in q): (i / n, k / seg) for i, g in enumerate(rings) for k, q in enumerate(g)}
    for p in o.data.polygons:
        t = [vs[min(vs, key=lambda q: (Vector(q) - o.data.vertices[v].co).length_squared)] for v in p.vertices]; hi = max(v for _, v in t) - min(v for _, v in t) > 0.5
        for l, (u, v) in zip(p.loop_indices, t): uv.data[l].uv = (0.004 + 0.992 * u, (row + 0.06 + 0.88 * (v + (1 if hi and v < 0.5 else 0))) / 4)
    return o


def build():
    # the board: a sawn outline that keeps the edge of the trunk
    top = smooth_line([(-0.600, 0.122), (-0.560, 0.125), (-0.500, 0.106), (-0.430, 0.080), (-0.360, 0.082), (-0.240, 0.096), (-0.120, 0.099), (-0.020, 0.092), (0.080, 0.098), (0.150, 0.112), (0.200, 0.120), (0.260, 0.110), (0.360, 0.104), (0.480, 0.100), (0.560, 0.092), (0.600, 0.074)], 60)
    low = smooth_line([(0.600, -0.080), (0.560, -0.098), (0.460, -0.106), (0.330, -0.103), (0.220, -0.094), (0.100, -0.100), (-0.040, -0.104), (-0.200, -0.098), (-0.330, -0.078), (-0.420, -0.070), (-0.490, -0.092), (-0.550, -0.121), (-0.590, -0.125)], 52)
    tail = smooth_line([(-0.597, -0.116), (-0.592, -0.070), (-0.578, -0.025), (-0.576, 0.015), (-0.588, 0.060), (-0.598, 0.110)], 12); wob = lambda x, y: (x, y + 0.0016 * noise.noise(Vector((x * 26, y * 3, 1.0))) + 0.0010 * noise.noise(Vector((x * 70, y * 3, 5.0))))
    raw = [Vector(p) for p in low + tail[1:-1] + top]; d = [0]
    for a, b in zip(raw, raw[1:] + raw[:1]): d.append(d[-1] + (b - a).length)
    out = []; k = 0; N = 260                                  # evenly spaced points, with the corners worn round
    for i in range(N):
        s = d[-1] * i / N
        while d[k + 1] < s: k += 1
        out.append(raw[k].lerp(raw[(k + 1) % len(raw)], (s - d[k]) / max(d[k + 1] - d[k], 1e-9)))
    for _ in range(5): out = [(out[i - 1] + out[i] * 2 + out[(i + 1) % N]) / 4 for i in range(N)]
    out = [wob(*p) for p in out]; H = 0.024; o = slab("tray", out, 0, H, "wood-tan-natural", edge=0.0035, seed=6, under=0.006, angle=60)
    bits = []
    for x, a in ((-0.535, 0.03), (0.545, -0.02)):               # bar pulls across the ends
        R = Matrix.Rotation(a, 3, "Z"); q = lambda y, z: Vector((x, 0, 0)) + R @ Vector((0, y, z)); bits.append(rod("pull", [q(-0.082, H + 0.030), q(-0.081, H + 0.030), q(0.081, H + 0.030), q(0.082, H + 0.030)], [0.0052, 0.0060, 0.0060, 0.0052], "metal-black-powder", 16))
        for y in (-0.048, 0.048): bits.append(rod("post", [q(y, H - 0.001), q(y, H + 0.028)], 0.0048, "metal-black-powder", 12))
    fuse("pulls", bits); cx = 0.330; basket(cx, H); z = H + 0.088; B = []
    crown = Vector((cx + 0.108, 0.010, z + 0.032))
    for k, (y, ty, lift) in enumerate(((-0.050, -0.030, 0.060), (-0.017, -0.010, 0.074), (0.018, 0.012, 0.074), (0.052, 0.030, 0.060))): B.append(banana(crown + Vector((0, (k - 1.5) * 0.009, -0.006)), (cx - 0.085 - 0.006 * (k % 2), y * 1.02, z + 0.004 + 0.002 * (k % 2)), lift, ty * 1.3, 1.0 + 0.03 * (k % 2), 11 + k))
    for k, (y, ty, lift) in enumerate(((-0.036, -0.028, 0.078), (0.000, 0.0, 0.090), (0.036, 0.028, 0.078))): B.append(banana(crown + Vector((0.002, (k - 1) * 0.010, 0.006)), (cx - 0.078 + 0.008 * (k % 2), y * 1.05, z + 0.038 + 0.003 * (k % 2)), lift, ty * 1.3, 0.97 + 0.03 * (k % 2), 21 + k))
    g = []
    for k in range(8): a = k / 8 * 2 * math.pi; g.append((0.013 + 0.004 * math.cos(2 * a), a))
    c = lathe("crown", [(0, 0.016), (0.006, 0.0155), (0.0105, 0.012), (0.0120, 0.004), (0.0125, -0.006), (0.0090, -0.012), (0, -0.013)], "banana-skin", segments=14, role="dynamic"); c.data.transform(Matrix.Diagonal((0.75, 1.75, 1.0, 1))); c.data.transform(Matrix.Translation(crown + Vector((0.004, 0, 0.0))) @ Matrix.Rotation(math.radians(62), 4, "Y")); uv = c.data.uv_layers.get("UVMap") or c.data.uv_layers.new(name="UVMap")
    for p in c.data.polygons:
        for l in p.loop_indices: v = c.data.vertices[c.data.loops[l].vertex_index].co; uv.data[l].uv = (0.012 + 0.04 * (1 if v.x < crown.x + 0.008 else 0), v.y * 3 + v.z * 3)
    B.append(c); f = fuse("bananas", B); f["role"] = "dynamic"
