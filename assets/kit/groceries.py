"""Shared shapes for food and drinks: cans, bottles, cartons, fruit, and vegetables."""
import random
from appliance import *
SHEET = 0.40                                                   # both label sheets are 0.40 m wide
LABEL = {"milk": (0.0, 0.0, 0.092, 0.180), "milk-back": (0.092, 0.0, 0.092, 0.180), "juice": (0.190, 0.0, 0.200, 0.075), "eggs": (0.190, 0.080, 0.110, 0.050), "ketchup": (0.190, 0.135, 0.060, 0.070), "mustard": (0.255, 0.135, 0.060, 0.055), "soy": (0.320, 0.135, 0.060, 0.060), "jam": (0.190, 0.210, 0.070, 0.050), "ranch": (0.265, 0.210, 0.060, 0.060), "hot": (0.330, 0.210, 0.055, 0.055), "pickles": (0.0, 0.185, 0.070, 0.045),
         "strawberry": (0.0, 0.290, 0.100, 0.050), "blueberry": (0.100, 0.290, 0.100, 0.050), "hummus": (0.205, 0.290, 0.080, 0.050), "cream-cheese": (0.290, 0.290, 0.105, 0.050), "butter": (0.0, 0.345, 0.130, 0.055), "salsa": (0.135, 0.345, 0.070, 0.050), "olives": (0.210, 0.345, 0.070, 0.050), "cheddar": (0.285, 0.345, 0.110, 0.055), "lemon": (0.0, 0.234, 0.060, 0.050), "cream": (0.065, 0.234, 0.055, 0.050), "pesto": (0.125, 0.234, 0.060, 0.050),
         "peas": (0.0, 0.0, 0.150, 0.190), "peas-side": (0.150, 0.0, 0.040, 0.190), "waffles": (0.195, 0.0, 0.200, 0.130), "waffles-top": (0.195, 0.131, 0.200, 0.059), "ice": (0.0, 0.195, 0.390, 0.085), "pizza-side": (0.0, 0.285, 0.255, 0.034), "pizza": (0.260, 0.285, 0.110, 0.110)}
SKIN = ["apple", "orange", "lemon", "grape", "pepper-red", "pepper-yellow", "carrot", "cucumber", "broccoli", "broccoli-stalk", "lettuce", "stem", "soup", "rice", "berries", "pasta"]; SK = "produce-skins"
FRIDGE, FROZEN = "label-food-fridge", "label-food-freezer"


def spot(name, u, v): x, y, w, h = LABEL[name]; return ((x + u * w) / SHEET, (y + v * h) / SHEET)


def picture(name, corners, sheet=FRIDGE): x, y, w, h = LABEL[name]; return quad(name, corners, sheet, (x / SHEET, y / SHEET, (x + w) / SHEET, (y + h) / SHEET))


def wrap(name, r, z0, z1, half, sheet=FRIDGE, facing=-90, n=16, at=(0, 0), ry=None, r1=None):
    """A label around a round bottle: half is how far it reaches to each side, in degrees."""
    V, U, F = [], [], []; ry = ry or r; r1 = r1 or r
    for i in range(n + 1):
        t = i / n; a = math.radians(facing - half + 2 * half * t)
        for v, z, k in ((0, z0, 1), (1, z1, r1 / r)): V.append((at[0] + r * k * math.cos(a), at[1] + ry * k * math.sin(a), z)); U.append(spot(name, t * 0.998 + 0.001, v * 0.998 + 0.001))
    F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); l = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for q in p.loop_indices: l.data[q].uv = U[me.loops[q].vertex_index]
    o = add(name, me, sheet); smooth(o, 60); return o


def skin_uv(o, name, scale=1.0, seed=0):
    """Puts the object's own long-and-round coordinates into its cell of the sheet. z is the long way."""
    i = SKIN.index(name); cx, cy = i % 4 / 4, i // 4 / 4; me = o.data; me.materials.clear(); me.materials.append(material(SK)); l = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); P = [v.co for v in me.vertices]; lo, hi = min(p.z for p in P), max(p.z for p in P); ru = min(1.0, math.pi * max(math.hypot(p.x, p.y) for p in P) / 0.15); rv = min(1.0, (hi - lo) / 0.15); ou, ov = (1 - ru) * ((seed * 0.37) % 1), (1 - rv) * ((seed * 0.61) % 1)      # small things use a small part of the skin
    for f in me.polygons:
        a = [math.atan2(P[v].y, P[v].x) / math.tau for v in f.vertices]; m = a[0]
        for q, v, b in zip(f.loop_indices, f.vertices, a):
            b += round(m - b); t = (P[v].z - lo) / max(hi - lo, 1e-6); u = 0.5 + 0.44 * math.sin(b * math.tau + seed) * scale; u, t = ou + u * ru, ov + t * rv; l.data[q].uv = (cx + (0.02 + 0.96 * min(max(u, 0), 1)) / 4, cy + (0.03 + 0.94 * t) / 4)
    return o


def place(o, at=(0, 0, 0), turn_=(0, 0, 0), k=1.0):
    o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn_[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn_[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn_[0]), 4, "X") @ Matrix.Scale(k, 4)); return o


def shape(name, profile, skin_, lobes=None, bend=0.0, segments=20, seed=0, rough=0.0):
    """A fruit: a lathe outline with lobes, a bend, and a little unevenness."""
    o = lathe(name, profile, SK, segments=segments); R = random.Random(seed); ph = [R.uniform(0, 6.28) for _ in range(6)]; H = max(z for _, z in profile)
    for v in o.data.vertices:
        c = v.co; a = math.atan2(c.y, c.x); r = math.hypot(c.x, c.y); t = c.z / H; f = 1 + (lobes(a, t) if lobes else 0) + rough * (math.sin(2 * a + ph[0] + 3 * t) + 0.7 * math.sin(3 * a + ph[1] - 4 * t) + 0.5 * math.sin(a + ph[2]))
        c.x = r * f * math.cos(a) + bend * math.sin(math.pi * t); c.y = r * f * math.sin(a)
    skin_uv(o, skin_, seed=seed); smooth(o, 80); return o


def stalk(points, r0, r1, skin_="stem", n=7): o = sweep("stalk", path(points, 4), ring(1.0, n), SK, up=(0.3, 0.9, 0.2), scale=lambda t: r0 + (r1 - r0) * t, hard=False, angle=80); return skin_uv(o, skin_)


def apple(seed): return [shape("apple", [(0.0, 0.0075), (0.007, 0.0040), (0.014, 0.0006), (0.021, 0.0022), (0.030, 0.0120), (0.0365, 0.0270), (0.0380, 0.0400), (0.0355, 0.0530), (0.0290, 0.0640), (0.0200, 0.0695), (0.0120, 0.0685), (0.0055, 0.0630), (0.0, 0.0585)], "apple", seed=seed, rough=0.012, lobes=lambda a, t: 0.02 * math.cos(5 * a) * (1 - t)), stalk([(0, 0, 0.058), (0.001, 0.001, 0.068), (0.004, 0.002, 0.078)], 0.0011, 0.0016)]


def ball(r, skin_, seed, squash=0.95, n=10):
    P = [(r * math.sin(math.pi * i / n), r * squash * (1 - math.cos(math.pi * i / n))) for i in range(n + 1)]; P[0] = (0, P[0][1]); P[-1] = (0, P[-1][1]); P[-2] = (P[-2][0], P[-2][1] - r * 0.01); return shape(skin_, P, skin_, seed=seed, rough=0.010)


def orange(seed): o = ball(0.0375, "orange", seed); b = turn("navel", [(0.0028, 0.0), (0.0022, 0.0009), (0.0, 0.0010)], SK, (0, 0, 0.0705), segments=6); skin_uv(b, "stem"); return [o, b]


def lemon(seed): return [shape("lemon", [(0.0, 0.0), (0.0045, 0.0010), (0.0075, 0.0050), (0.0130, 0.0105), (0.0215, 0.0200), (0.0265, 0.0330), (0.0272, 0.0420), (0.0245, 0.0550), (0.0170, 0.0670), (0.0095, 0.0735), (0.0060, 0.0790), (0.0, 0.0805)], "lemon", seed=seed, rough=0.012)]


def pepper(color, seed):
    P = [(0.0, 0.0045), (0.010, 0.0020), (0.019, 0.0010), (0.0275, 0.0060), (0.0320, 0.0170), (0.0345, 0.0350), (0.0375, 0.0530), (0.0390, 0.0670), (0.0365, 0.0790), (0.0290, 0.0860), (0.0190, 0.0850), (0.0105, 0.0790), (0.0, 0.0765)]; f = lambda a, t: 0.075 * abs(math.cos(2 * a + seed)) ** 0.7 * (0.5 + 0.5 * t) + (0.05 * math.cos(4 * a + 2 * seed) * (1 - t))
    o = shape("pepper", P, color, lobes=f, segments=32, seed=seed, rough=0.014, bend=0.003); s = stalk([(0, 0, 0.0775), (0.001, 0, 0.0880), (0.005, 0.002, 0.1040)], 0.0058, 0.0042, n=8); c = turn("cap", [(0.0125, 0.0775), (0.0110, 0.0812), (0.0060, 0.0825), (0.0, 0.0825)], SK, segments=10); return [o, s, skin_uv(c, "stem")]


def carrot(seed, l=0.19, r=0.0145):
    R = random.Random(seed); P = [(0.0, 0.0), (0.0016, l * 0.03), (0.0030, l * 0.10), (r * 0.42, l * 0.28), (r * 0.62, l * 0.48), (r * 0.80, l * 0.68), (r * 0.95, l * 0.86), (r, l * 0.94), (r * 0.86, l * 0.985), (r * 0.40, l), (0.0, l * 0.996)]
    out = [shape("carrot", P, "carrot", seed=seed, bend=R.uniform(-0.006, 0.006), rough=0.02, segments=14)]
    for i in range(5): a = R.uniform(0, 6.28); k = R.uniform(0.3, 1); out.append(stalk([(0.002 * math.cos(a), 0.002 * math.sin(a), l * 0.99), (0.005 * k * math.cos(a), 0.005 * k * math.sin(a), l + 0.012), (0.010 * k * math.cos(a), 0.010 * k * math.sin(a), l + R.uniform(0.018, 0.032))], 0.0016, 0.0011, n=5))
    return out


def cucumber(seed): return [shape("cucumber", [(0.0, 0.0), (0.0080, 0.0012), (0.0140, 0.0060), (0.0180, 0.0170), (0.0200, 0.0400), (0.0205, 0.0900), (0.0202, 0.1500), (0.0185, 0.1850), (0.0145, 0.2000), (0.0085, 0.2065), (0.0, 0.2080)], "cucumber", seed=seed, bend=0.007, rough=0.012, segments=18)]


def broccoli(seed, k=1.0):
    R = random.Random(seed); out = [stalk([(0, 0, 0.0), (0.001, 0, 0.030), (0.0, 0, 0.055)], 0.0150, 0.0190, "broccoli-stalk", n=10)]; c = turn("cut", [(0.0150, 0.0), (0.0, -0.0004)], SK, segments=10); out.append(skin_uv(c, "broccoli-stalk")); n = 26
    for i in range(n):                                          # florets on a dome
        t = (i + 0.5) / n; ph = math.acos(1 - t * 0.98); a = i * 2.39996; r = 0.043; p = Vector((r * math.sin(ph) * math.cos(a), r * math.sin(ph) * math.sin(a), 0.060 + 0.034 * math.cos(ph))); q = R.uniform(0.0120, 0.0155) * (0.92 if t > 0.75 else 1)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=q); o = bpy.context.object; me = o.data; bpy.data.objects.remove(o)
        for v in me.vertices: d = v.co.normalized(); v.co *= 1 + 0.10 * math.sin(d.x * 9 + i) * math.sin(d.y * 9 + 2 * i) * 1.0 + R.uniform(-0.05, 0.05); v.co.z *= 0.9
        me.transform(Matrix.Translation(p)); o = add("floret", me, SK); smooth(o, 70); uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap"); j = SKIN.index("broccoli"); u0, v0 = R.uniform(0.15, 0.6), R.uniform(0.15, 0.6)
        for f in me.polygons:
            for l in f.loop_indices: w = me.vertices[me.loops[l].vertex_index].co - p; uv.data[l].uv = (j % 4 / 4 + (u0 + (w.x + w.z * 0.5) / 0.15 + 0.12) / 4, j // 4 / 4 + (v0 + (w.y + w.z * 0.5) / 0.15 + 0.12) / 4)
        out.append(o)
        if t > 0.35 and i % 2 == 0: out.append(stalk([(0, 0, 0.040), tuple(p * 0.5 + Vector((0, 0, 0.026))), tuple(p)], 0.0055, 0.0045, "broccoli-stalk", n=6))
    return out


def lettuce(seed, l=0.23):
    """Romaine lying on its side comes from turning this upright head."""
    R = random.Random(seed); out = []; n = 17; j = SKIN.index("lettuce")
    for i in range(n):
        t = i / (n - 1); a = i * 2.39996; L_ = l * (0.70 + 0.30 * t); W = 0.034 + 0.026 * t; open_ = 0.010 + 0.034 * t ** 1.3; nu, nv = 8, 11; V, U = [], []; ph = R.uniform(0, 6.28)
        for q in range(nv + 1):
            s = q / nv; w = W * (0.30 + 0.70 * math.sin(min(1.0, s * 1.15) * math.pi / 2)) * (1 if s < 0.8 else math.sqrt(max(0.0, 1 - ((s - 0.8) / 0.215) ** 2))); rad = 0.006 + open_ * math.sin(s * 2.72) ** 0.9 * (1.0 + 0.10 * s)
            for p in range(nu + 1): u = p / nu * 2 - 1; e = abs(u) ** 2 * s; ruff = 0.0042 * e * math.sin(s * 30 + u * 5 + ph) + 0.0020 * s * math.sin(u * 9 + s * 14 + ph); ang = a + u * w / max(rad + 0.018, 0.02) * 0.95; rr_ = rad + ruff + 0.003 * (1 - abs(u)) * -1; V.append((rr_ * math.cos(ang), rr_ * math.sin(ang), L_ * s + 0.004 * e * math.sin(u * 7 + ph))); U.append(((j % 4 + 0.5 + u * 0.47) / 4, (j // 4 + 0.03 + 0.94 * s) / 4))
        F = [(b, b + 1, b + nu + 2, b + nu + 1) for q in range(nv) for b in (q * (nu + 1) + p for p in range(nu))]; me = bpy.data.meshes.new("leaf"); me.from_pydata(V, [], F); u_ = me.uv_layers.new(name="UVMap")
        for f in me.polygons:
            for q in f.loop_indices: u_.data[q].uv = U[me.loops[q].vertex_index]
        o = add("leaf", me, SK); smooth(o, 70); out.append(o)
    b = turn("root", [(0.0, -0.004), (0.0130, -0.003), (0.0155, 0.002), (0.0130, 0.012), (0.0, 0.014)], SK, segments=12); out.append(skin_uv(b, "broccoli-stalk")); return out


def grapes(seed, count=34):
    R = random.Random(seed); out = []; P = []
    for _ in range(6000):
        if len(P) == count: break
        x = R.uniform(-0.075, 0.075); w = 0.032 * math.sqrt(max(0, 1 - ((x + 0.012) / 0.088) ** 2)); p = Vector((x, R.uniform(-w, w), 0.0105 + R.choice((0, 0, 0.0145, 0.026)) * (1 if abs(x) < 0.05 else 0)))
        if all((p - q).length > 0.0175 for q in P): P.append(p)
    for i, p in enumerate(P): o = ball(R.uniform(0.0096, 0.0110), "grape", i, squash=1.08, n=7); place(o, (0, 0, -0.0112)); place(o, tuple(p), (R.uniform(0, 180), R.uniform(0, 180), 0)); lo = min(v.co.z for v in o.data.vertices); lo < 0 and place(o, (0, 0, -lo)); out.append(o)
    out.append(stalk([(-0.055, 0, 0.018), (0.0, 0.002, 0.030), (0.060, 0, 0.026), (0.098, 0.004, 0.030)], 0.0012, 0.0021, n=6)); return out


def lying(parts, at, spin_=0.0, rest=0.0, side=0.0):
    """Tips an upright vegetable onto its side: its top points along spin_ (0 is +x)."""
    for o in parts: place(o, (0, 0, 0), (0, 90, 0))
    for o in parts: side and place(o, (0, 0, 0), (side, 0, 0))
    lo = min(v.co.z for o in parts for v in o.data.vertices)
    for o in parts: place(o, (at[0], at[1], at[2] - lo + rest), (0, 0, spin_))
    return parts


def standing(parts, at, tilt=(0, 0, 0)):
    for o in parts: place(o, (0, 0, 0), tilt)
    lo = min(v.co.z for o in parts for v in o.data.vertices)
    for o in parts: place(o, (at[0], at[1], at[2] - lo))
    return parts


# ---------------------------------------------------------------- cans
def can(art, seg=32):
    """A 12 oz can: outside wall with the print, bare ends, a lid with a real opening, and the loose parts: mouth and tab."""
    END = "metal-can-end"; CW = math.pi * 0.0662; side = [(0.0268, 0.0042), (0.0305, 0.0085), (0.0327, 0.0150), (0.0330, 0.0185), (0.0330, 0.1005), (0.0327, 0.1035), (0.0312, 0.1078), (0.0290, 0.1130), (0.0278, 0.1160), (0.0272, 0.1178)]
    V, F, U = [], [], []; L = [0.0]
    for (a, b), (c, d) in zip(side, side[1:]): L.append(L[-1] + math.hypot(c - a, d - b))
    for i in range(seg + 1):
        a = -math.pi / 2 - math.pi / 2 + i * math.tau / seg
        for (r, z), s in zip(side, L): V.append((r * math.cos(a), r * math.sin(a), z)); U.append((i / seg, s / L[-1]))
    n = len(side); F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(seg) for j in range(n - 1)]; me = bpy.data.meshes.new("wall"); me.from_pydata(V, [], F); l = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for q in p.loop_indices: l.data[q].uv = U[me.loops[q].vertex_index]
    wall = add("wall", me, art); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bm.to_mesh(me); bm.free(); smooth(wall, 60)
    P = [wall, lathe("base", [(0.0, 0.0102), (0.0212, 0.0045), (0.0240, 0.0), (0.0268, 0.0042)], END, segments=seg)]
    TOP = 0.1185; P.append(lathe("rim", [(0.0272, 0.1178), (0.0277, 0.1195), (0.0274, 0.1214), (0.0264, 0.1220), (0.0256, 0.1208), (0.0236, 0.1163), (0.0220, TOP)], END, segments=seg))
    # lid with its opening
    hole = [(0.0118 * math.copysign(abs(math.cos(a)) ** 0.86, math.cos(a)), -0.0117 + 0.0086 * math.copysign(abs(math.sin(a)) ** 0.9, math.sin(a))) for a in (i * math.tau / 22 for i in range(22))]
    def sheet(name, loops, z, mat):
        bm = bmesh.new(); E = []
        for loop in loops: vs = [bm.verts.new((x, y, z)) for x, y in loop]; E += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=E, normal=(0, 0, 1))
        for f in bm.faces:
            if f.normal.z < 0: f.normal_flip()
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name, me, mat)
    P.append(sheet("lid", [[(0.0220 * math.cos(i * math.tau / seg), 0.0220 * math.sin(i * math.tau / seg)) for i in range(seg)], hole], TOP, END)); lip = lambda k, z: [Vector((x * k, -0.0117 + (y + 0.0117) * k, z)) for x, y in hole]
    P += [skin("lip", [lip(1.0, TOP), lip(1.0, TOP - 0.0009)], END, caps=(False, False), hard=False), skin("score", [lip(1.055, TOP + 0.00005), lip(1.04, TOP + 0.00022), lip(1.02, TOP + 0.00022), lip(1.0, TOP)], END, caps=(False, False), hard=False, angle=80)]
    P += [turn("rivet", [(0.0031, TOP), (0.0029, TOP + 0.0019), (0.0021, TOP + 0.0024), (0.0, TOP + 0.0024)], END, segments=14), lathe("inside", [(0.0, 0.012), (0.028, 0.013), (0.0318, 0.020), (0.0318, 0.1000), (0.0222, TOP - 0.0008)][::-1], END, segments=16)]
    for f in P[-1].data.polygons:
        c = f.center
        if c.x * f.normal.x + c.y * f.normal.y > 0: P[-1].data.flip_normals(); break
    body = together("can", P, "dynamic")
    m = sheet("mouth", [[(x * 0.985, -0.0117 + (y + 0.0117) * 0.985) for x, y in hole]], TOP - 0.00025, END); d = skin("dent", [[Vector((0.0070 * math.cos(a), -0.0125 + 0.0042 * math.sin(a), TOP - 0.0002)) for a in (i * math.tau / 14 for i in range(14))], [Vector((0.0062 * math.cos(a), -0.0125 + 0.0034 * math.sin(a), TOP + 0.00025)) for a in (i * math.tau / 14 for i in range(14))]], END, caps=(False, False), hard=False); e = sheet("dent-top", [[(0.0062 * math.cos(a), -0.0125 + 0.0034 * math.sin(a)) for a in (i * math.tau / 14 for i in range(14))]], TOP + 0.00025, END); under = sheet("under", [[(x * 0.985, -0.0117 + (y + 0.0117) * 0.985) for x, y in hole]], TOP - 0.0005, END); under.data.flip_normals()
    pivot(together("mouth", [m, d, e, under]), (0, -0.0034, TOP - 0.0004))
    # tab: nose over the opening, finger ring behind
    zt = TOP + 0.0016; out = lambda k, z: [Vector((x * (1 - k / 0.0072), y0, z)) for x, y0 in ((0.0074 * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)) * (1.0 if math.sin(a) > 0 else 0.92), (0.0042 + (0.0132 - k) * math.copysign(abs(math.sin(a)) ** 0.80, math.sin(a)))) for a in (i * math.tau / 24 for i in range(24)))]
    ring_ = [Vector((0.0046 * math.copysign(abs(math.cos(a)) ** 0.85, math.cos(a)), 0.0108 + 0.0040 * math.sin(a), 0)) for a in (i * math.tau / 24 for i in range(24))]; at = lambda z, k=1.0: [Vector((p.x * k, 0.0108 + (p.y - 0.0108) * k, z)) for p in ring_]
    tab = skin("tab", [out(0.0006, zt), out(0, zt + 0.0004), out(0, zt + 0.0010), out(0.0007, zt + 0.0014)], END, caps=(False, False), hard=False, angle=60); two = []
    for z, fl in ((zt + 0.0014, False), (zt, True)): k = [(p.x, p.y) for p in out(0.0007 if not fl else 0.0006, 0)]; s = sheet("face", [k, [(p.x, p.y) for p in ring_]], z, END); fl and s.data.flip_normals(); two.append(s)
    hole_ = skin("ring", [at(zt), at(zt + 0.0014)], END, caps=(False, False), hard=False, angle=60); hole_.data.flip_normals() if hole_.data.polygons[0].normal.dot(hole_.data.polygons[0].center - Vector((0, 0.0108, zt))) > 0 else None
    pivot(together("tab", [tab, hole_] + two), (0, 0.0, zt + 0.0004))


def tube_bottle(name, prof, mat, at=(0, 0), seg=32, ry=1.0):
    o = lathe(name, prof, mat, segments=seg); ry != 1 and o.data.transform(Matrix.Diagonal((1, ry, 1, 1))); o.data.transform(Matrix.Translation((*at, 0))); return o


def cap(r, z0, z1, mat, at=(0, 0), ribs=True, seg=36):
    """A screw cap with fine ribs."""
    o = lathe("cap", [(r * 0.97, z0), (r, z0 + 0.0008), (r, z1 - 0.0016), (r * 0.94, z1 - 0.0003), (r * 0.86, z1), (0, z1)], mat, segments=seg)
    if ribs:
        for i, v in enumerate(o.data.vertices):
            if z0 + 0.0005 < v.co.z < z1 - 0.001: k = 1 + 0.018 * (1 if (i % seg) % 2 else -1); v.co.x *= k; v.co.y *= k
    o.data.transform(Matrix.Translation((*at, 0))); return o


def jar(label, inside, h=0.120, r=0.036, at=(0, 0), top="plastic-white", glass=None):
    """A jar of something: its content, a lid, a label, and clear glass around it, which goes into the list glass."""
    t = lambda q, w=0.0: [(0.0, 0.0010 + q), (r * 0.80 - q, 0.0006 + q), (r * 0.95 - q, 0.0024 + q), (r - q, 0.0080 + q), (r - q, h * 0.74), (r * 0.94 - q, h * 0.80), (r * 0.84 - q, h * 0.855 - w)]
    glass is not None and glass.append(tube_bottle("jar", [*t(0.0), (r * 0.84, h * 0.90)], "glass-container", at)); k = tube_bottle("inside", [*t(0.0022, h * 0.02), (0.0, h * 0.835)], inside, at)
    return [k, wrap(label, r + 0.0003, h * 0.20, h * 0.20 + 0.72 * 2 * r * 0.72, 57, at=at), cap(r * 0.90, h * 0.865, h, top, at)]


def cup(label, h=0.078, r0=0.029, r1=0.036, at=(0, 0), z=0.0):
    """A yogurt cup with a foil lid. It gets wider toward the top."""
    P = [tube_bottle("cup", [(0.0, 0.0016), (r0 * 0.86, 0.0016), (r0 * 0.93, 0.0), (r0, 0.0018), (r1, h - 0.005), (r1 + 0.0024, h - 0.0045), (r1 + 0.0026, h - 0.0012), (r1 + 0.0022, h)], "plastic-white"), tube_bottle("foil", [(r1 + 0.0031, h - 0.0012), (r1 + 0.0030, h + 0.0002), (r1 - 0.002, h + 0.0006), (0.0, h + 0.0001)], "steel-brushed")]
    a, b = 0.012, h - 0.012; w = lambda q: r0 + (r1 - r0) * (q - 0.0018) / (h - 0.0068) + 0.0003; P.append(wrap(label, w(a), a, b, 80, r1=w(b))); [o.data.transform(Matrix.Translation((*at, z))) for o in P]; return P
