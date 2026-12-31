"""Open wall clock: a dark stepped rim, worn gold Roman numerals as spokes, and a small white-washed plank dial. Faces -Y; the hands rest at 12."""
from bl.common import *
from lampkit import *

R, C = 0.255, 0.255                                         # radius, height of the axis
GOLD, RIM, HAND = "metal-gold-distressed", "paint-brown-black", "metal-black-powder"
NUMERALS = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


def slab(bm, quad, y0, y1, bevel=0.0012, shift=0.0):
    """A flat bar: four corners seen from the front (x, z), its front at y0 with a small slope around it, its back at y1. The worn finish runs along it."""
    q = [Vector(p) for p in quad]; lay = bm.loops.layers.uv.verify(); su, sv = material_spec(GOLD)["size_m"]; along = (q[3] - q[0]).normalized(); across = Vector((along.y, -along.x))
    inner = [p + ((q[(i + 1) % 4] - p).normalized() + (q[i - 1] - p).normalized()) * bevel for i, p in enumerate(q)]
    rows = [[bm.verts.new((p.x, y, p.y)) for p in ps] for ps, y in ((inner, y0), (q, y0 + bevel * 0.8), (q, y1))]; faces = [bm.faces.new(rows[0]), bm.faces.new(rows[2][::-1])]
    for a, b in zip(rows, rows[1:]):
        for k in range(4): faces.append(bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k])))
    for f in faces:
        for l in f.loops: d = Vector((l.vert.co.x, l.vert.co.z)) - q[0]; l[lay].uv = ((d.dot(across) + (l.vert.co.y - y0) * 0.8 + shift) / su, (d.dot(along) + shift * 1.7) / sv)


def numerals():
    bm = bmesh.new(); lo, hi = 0.1125, 0.2100; thick, thin = 0.0122, 0.0060
    for h, text in enumerate(NUMERALS):
        a = 2 * math.pi * h / 12; out, side = Vector((math.sin(a), math.cos(a))), Vector((math.cos(a), -math.sin(a))); wide = {"I": 0.0165, "V": 0.0350, "X": 0.0350}; total = sum(wide[c] for c in text); fit = min(1, 0.0800 / total)
        def at(x, r): return side * (x * fit * (0.50 + 0.50 * (r - lo) / (hi - lo))) + out * r
        def stroke(x0, x1, w, front=-0.0165): slab(bm, [at(x0 - w / 2, lo), at(x0 + w / 2, lo), at(x1 + w / 2, hi), at(x1 - w / 2, hi)], front, -0.0085, shift=0.0137 * (h * 5 + round(x0 * 900)))
        x = -total / 2
        for c in text:
            m = x + wide[c] / 2
            if c == "I": stroke(m, m, thick)
            if c == "V": stroke(m - 0.0015, m - 0.0105, thick); stroke(m + 0.0010, m + 0.0120, thin, -0.0158)
            if c == "X": stroke(m + 0.0098, m - 0.0098, thick); stroke(m - 0.0105, m + 0.0105, thin, -0.0158)
            x += wide[c]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("numerals"); bm.to_mesh(me); bm.free(); me.uv_layers[0].name = "UVMap"; o = add("numerals", me, GOLD); harden(o, 20); return o


def round_part(name, profile, mat, segments, angle=35, role="shell", turn=False):
    """profile: (radius, distance in front of the middle)."""
    o = turned(name, profile, mat, segments=segments, role=role, turn=turn); smooth(o, angle); return place(o, (0, 0, 0), (0, -1, 0))


def hand(name, half, y):
    """A flat hand that points up. half: (height, half width). Slightly thicker along the middle, like cut and pressed sheet."""
    half = curve(half, 3 * (len(half) - 1)); bm = bmesh.new(); L = [[bm.verts.new((s * w, y - (0.0009 if s == 0 else 0.0004), z)) for s in (-1, 0, 1)] for z, w in half]; B = [[bm.verts.new((s * w, y + 0.0004, z)) for s in (-1, 1)] for z, w in half]
    for a, b, c, d in zip(L, L[1:], B, B[1:]):
        for f in ((a[0], a[1], b[1], b[0]), (a[1], a[2], b[2], b[1]), (c[1], c[0], d[0], d[1]), (a[0], b[0], d[0], c[0]), (b[2], a[2], c[1], d[1])): bm.faces.new(f)
    for l, b in ((L[0], B[0]), (L[-1], B[-1])): bm.faces.new((l[0], l[1], l[2], b[1], b[0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, HAND, role="dynamic"); smooth(o, 40); world_uv(o)
    hub = lathe("hub", [(0.0095, -0.0004), (0.0095, 0.0006), (0.0080, 0.0012), (0, 0.0012)], HAND, segments=20, role="dynamic"); smooth(hub, 40); fuse(name, [o, place(hub, (0, y, 0), (0, -1, 0))]); o.location = (0, 0, C); return o


def build():
    tail = [(-0.0605, 0.0008), (-0.0595, 0.0050), (-0.0565, 0.0088), (-0.0520, 0.0112), (-0.0475, 0.0118), (-0.0430, 0.0108), (-0.0390, 0.0080), (-0.0365, 0.0044), (-0.0345, 0.0028), (0.0, 0.0027)]
    spade = lambda z, s: [(z - 0.018 * s, 0.0027), (z - 0.0145 * s, 0.0040 * s), (z - 0.0120 * s, 0.0085 * s), (z - 0.0080 * s, 0.0122 * s), (z - 0.0030 * s, 0.0134 * s), (z + 0.0030 * s, 0.0118 * s), (z + 0.0090 * s, 0.0080 * s), (z + 0.0150 * s, 0.0045 * s), (z + 0.0220 * s, 0.0024 * s)]
    parts = [round_part("rim", [(0.2075, -0.0040), (0.2070, 0.0060), (0.2085, 0.0100), (0.2120, 0.0125), (0.2165, 0.0135), (0.2180, 0.0150), (0.2185, 0.0190), (0.2215, 0.0232), (0.2270, 0.0250), (0.2340, 0.0245), (0.2395, 0.0215), (0.2420, 0.0175), (0.2430, 0.0145), (0.2475, 0.0130), (0.2525, 0.0090), (0.2550, 0.0030), (0.2550, -0.0200), (0.2525, -0.0250), (0.2150, -0.0250), (0.2075, -0.0230), (0.2075, -0.0040)], RIM, 96, 32),
             numerals(), round_part("ring", [(0.1090, 0.0080), (0.1090, 0.0180), (0.1105, 0.0195), (0.1135, 0.0195), (0.1150, 0.0180), (0.1150, 0.0080), (0.1090, 0.0080)], GOLD, 72, turn=True), round_part("back", [(0.1100, 0.0040), (0.1100, 0.0125), (0, 0.0125)], "paint-brown-black", 40)]
    # dial: four upright planks with fine gaps, cut to a circle
    r, cuts, bm = 0.1092, [-0.1092, -0.0530, 0.0035, 0.0585, 0.1092], bmesh.new()
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        a, b = a + 0.0006, b - 0.0006; xs = [a + (b - a) * i / 8 for i in range(9)]; up = [(x, math.sqrt(max(r * r - x * x, 0))) for x in xs]; ring = up + [(x, -z) for x, z in up[::-1]]; ring = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-5]
        m = Vector(((a + b) / 2, 0)); f = [bm.verts.new((x + math.copysign(0.0006, m.x - x), -0.0148 - 0.0002 * (k % 2), z * 0.996)) for x, z in ring]; s = [bm.verts.new((x, -0.0141, z)) for x, z in ring]; g = [bm.verts.new((x, -0.0120, z)) for x, z in ring]; bm.faces.new(f)
        for u, v in ((f, s), (s, g)):
            for i in range(len(ring)): j = (i + 1) % len(ring); bm.faces.new((u[i], u[j], v[j], v[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("dial"); bm.to_mesh(me); bm.free(); o = add("dial", me, "wood-whitewash"); harden(o, 25); world_uv(o); parts.append(o)
    post = lathe("post", [(0.0035, 0.0140), (0.0035, 0.0205), (0.0030, 0.0212), (0, 0.0214)], "metal-brass-polished", segments=20); parts.append(place(post, (0, 0, 0), (0, -1, 0)))
    o = fuse("clock", parts); o.location = (0, 0, C); apply_transform(o)
    hand("hand-hour", tail + spade(0.066, 1.0) + [(0.0980, 0.0014), (0.1080, 0.0004)], -0.0168); hand("hand-minute", tail + spade(0.088, 0.95) + [(0.1180, 0.0014), (0.1330, 0.0004)], -0.0188)
