"""Ceiling fan on a sloped ceiling: polished nickel, five espresso blades, one frosted bowl. Origin: where the rod's axis meets the ceiling.
The ceiling rises 0.335 per meter toward -Y. Everything that turns is one object, `spin`."""
from bl.common import *
from lampkit import *

NICKEL, RISE = "metal-nickel-polished", 0.335
HUB, ARM_Z, BLADES = 0.092, -0.722, 5


def blade_outline(steps=6):
    """Half of a blade from above: distance from the axis, half width."""
    root, tip = 0.205, 0.760; w = lambda r: 0.056 + 0.0145 * math.sin(math.pi / 2 * min(1, (r - root) / 0.33)) - 0.002 * max(0, (r - 0.60) / 0.16)
    pts = [(root, 0.0), (root + 0.0006, 0.034), (root + 0.003, 0.043), (root + 0.0085, 0.0500), (root + 0.018, w(root))]
    pts += [(root + 0.018 + (tip - 0.052 - root) * t / steps, w(root + 0.018 + (tip - 0.052 - root) * t / steps)) for t in range(1, steps + 1)]
    e = pts[-1]; R = tip - 0.007 - e[0]; pts += [(e[0] + R * math.sin(math.radians(a)), e[1] - 0.030 * (1 - math.cos(math.radians(a)))) for a in (18, 34, 50, 66, 82)]
    pts += [(tip - 0.0022, 0.022), (tip, 0.0)]; return pts


def blade(i):
    half = blade_outline(); ring = half + [(r, -w) for r, w in half[-2:0:-1]]; T, c = 0.0060, 0.0012; su, sv = material_spec("wood-espresso")["size_m"]
    cx = 0.48; inset = lambda k: [(cx + (r - cx) * (1 - k / 0.28), w * (1 - k / 0.07)) for r, w in ring]
    levels = [(c, -T / 2), (0, -T / 2 + c), (0, T / 2 - c), (c, T / 2)]; bm = bmesh.new(); L = [[bm.verts.new((x, y, z)) for x, y in inset(k)] for k, z in levels]; n = len(ring)
    for a, b in zip(L, L[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    for R, flip in ((L[0], True), (L[-1], False)):       # flat faces in strips across the blade, so that they stay tidy
        m = len(half)
        for j in range(m - 1):
            q = [R[j], R[j + 1], R[(n - j - 1) % n], R[(n - j) % n]]; q = list(dict.fromkeys(q)); q = q[::-1] if not flip else q
            if len(q) > 2: bm.faces.new(q[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops: v = l.vert.co; l[uv].uv = ((v.x + 0.37 * i) / su, (v.y + v.z * (abs(f.normal.z) < 0.5) + 0.21 * i) / sv)
    me = bpy.data.meshes.new("blade"); bm.to_mesh(me); bm.free(); o = add("blade", me, "wood-espresso", role="dynamic"); harden(o, 40)
    o.data.transform(Matrix.Translation((0, 0, ARM_Z - 0.004)) @ Matrix.Rotation(math.radians(-12), 4, "X")); return o


def bar_along(name, pts, sizes, mat, closed=False, n=8):
    """A flat, soft-edged bar along points: sizes are (width, thickness)."""
    P = [Vector(p) for p in pts]; m = len(P); bm = bmesh.new(); loops = []
    for i, p in enumerate(P):
        a, b = (P[(i - 1) % m], P[(i + 1) % m]) if closed else (P[max(i - 1, 0)], P[min(i + 1, m - 1)]); t = (b - a).normalized(); y = t.cross(Vector((0, 0, 1))).normalized(); z = y.cross(t); w, h = sizes[i % len(sizes)]
        loops.append([bm.verts.new(p + y * w / 2 * math.copysign(abs(math.cos(q)) ** 0.7, math.cos(q)) + z * h / 2 * math.copysign(abs(math.sin(q)) ** 0.7, math.sin(q))) for q in (2 * math.pi * (k + 0.5) / n for k in range(n))])
    for i in range(m if closed else m - 1):
        a, b = loops[i], loops[(i + 1) % m]
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if not closed: bm.faces.new(loops[0]); bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 60); return o


def arm():
    """Polished blade iron: a curved neck that opens into a long loop under the blade."""
    z = ARM_Z; tilt = Matrix.Translation((0, 0, z - 0.011)) @ Matrix.Rotation(math.radians(-12), 4, "X")
    neck = bar_along("neck", [(0.078, 0, z + 0.004), (0.100, 0, z + 0.002), (0.125, 0, z - 0.006), (0.150, 0, z - 0.012), (0.172, 0, z - 0.0122), (0.189, 0, z - 0.0112)], [(0.036, 0.008), (0.029, 0.009), (0.020, 0.010), (0.016, 0.010), (0.017, 0.008), (0.021, 0.006)], NICKEL)
    a, b, w = 0.186, 0.300, 0.0245; half = [(a, 0.004), (a + 0.004, 0.0105), (a + 0.012, 0.0145), (a + 0.050, 0.0190), (b - 0.013, w), (b - 0.006, w - 0.0018), (b - 0.0015, w - 0.0065), (b, w - 0.0135)]; loop = half + [(x, -y) for x, y in half[::-1]]
    wide = lambda x: 0.0145 + (x - a - 0.012) * (w - 0.0145) / (b - a - 0.025)
    ring = bar_along("loop", [(x, y, 0) for x, y in loop], [(0.0090, 0.007)], NICKEL, closed=True); ring.data.transform(tilt); parts = [neck, ring]
    for x in (0.228, 0.276):                               # the screws hold the blade through a cross bar
        c = bar_along("cross", [(x, -wide(x), 0.001), (x, wide(x), 0.001)], [(0.011, 0.004)], NICKEL); s = lathe("screw", [(0.0042, -0.0045), (0.0036, -0.0032), (0.0044, -0.0010), (0.0044, 0)][::-1] + [(0, -0.0050)], NICKEL, segments=8, role="dynamic")
        s.location = (x, 0, 0); apply_transform(s)
        for o in (c, s): o.data.transform(tilt); parts.append(o)
    return parts


def build():
    # ---- parts that stay still
    canopy = turned("canopy", [(0.0700, 0.0005), (0.0712, -0.003), (0.0712, -0.007), (0.0690, -0.010), (0.0685, -0.014), (0.0655, -0.026), (0.0585, -0.038), (0.0475, -0.048), (0.0350, -0.0545), (0.0265, -0.0565), (0.0240, -0.0555), (0.0225, -0.052)], NICKEL, segments=36, role="shell"); smooth(canopy, 30)
    n = Vector((0, RISE, 1)).normalized(); y = 0.057 * n.y; canopy.data.transform(Matrix.Translation((0, y, -RISE * y)) @ Matrix.Rotation(-math.atan(RISE), 4, "X"))
    fixed = [canopy, turned("rod", [(0.0, -0.036), (0.014, -0.040), (0.0205, -0.048), (0.0215, -0.055), (0.0185, -0.063), (0.0118, -0.068), (0.0108, -0.070), (0.0108, -0.548)], NICKEL, segments=20, role="shell")]
    kit = turned("light-kit", [(0.062, -0.727), (0.068, -0.728), (0.0715, -0.731), (0.0715, -0.735), (0.0665, -0.738), (0.0655, -0.744), (0.0700, -0.747), (0.0725, -0.750), (0.0700, -0.753), (0.0665, -0.756), (0.0675, -0.762), (0.0760, -0.766), (0.0980, -0.768), (0.1030, -0.7705), (0.1030, -0.774), (0.0960, -0.776), (0.012, -0.777), (0.0045, -0.780), (0.0045, -0.926)], NICKEL, segments=32, role="shell"); smooth(kit, 30); fixed.append(kit)
    outside = [(0.1610, -0.7795), (0.1590, -0.7830), (0.1520, -0.7875), (0.1410, -0.7935), (0.1310, -0.8020), (0.1240, -0.8140), (0.1195, -0.8300), (0.1140, -0.8500), (0.1045, -0.8710), (0.0900, -0.8910), (0.0700, -0.9085), (0.0480, -0.9205), (0.0260, -0.9275), (0.0060, -0.9300)]
    inside = [(max(r - 0.0042, 0.0055), z + 0.0030 * min(1, i / 4) + (0.0012 if i < 3 else 0)) for i, (r, z) in enumerate(outside)]
    bowl = turned("bowl", [(0.1575, -0.7780)] + outside + inside[::-2] + [(0.1575, -0.7780)], "glass-frosted-cream", segments=48, role="shell"); smooth(bowl, 70)
    cap = turned("finial", [(0.0050, -0.9225), (0.0350, -0.9235), (0.0372, -0.9265), (0.0350, -0.9310), (0.0270, -0.9375), (0.0165, -0.9430), (0.0085, -0.9470), (0.0060, -0.9500), (0.0072, -0.9535), (0.0064, -0.9575), (0.0030, -0.9605), (0, -0.9612)], "metal-bronze-dark", segments=18, role="dynamic"); smooth(cap, 45)
    for s in (-1, 1):
        at, d = Vector((s * 0.038, 0, -0.792)), Vector((s * 0.42, 0, -1)); bulb(f"bulb-{1 if s < 0 else 2}", at, d, size=0.80, segments=12); sock = lathe("socket", [(0, -0.026), (0.013, -0.026), (0.0145, -0.022), (0.0145, 0), (0.0120, 0.001)], "plastic-white", segments=16, role="dynamic"); fixed.append(place(sock, at, d))
    fuse("fan-fixed", fixed)
    # ---- parts that turn
    motor = turned("motor", [(0.0115, -0.546), (0.0205, -0.5475), (0.0225, -0.553), (0.0400, -0.5545), (0.0750, -0.5590), (0.1080, -0.5670), (0.1320, -0.5770), (0.1480, -0.5880), (0.1536, -0.5935), (0.1575, -0.5965), (0.1625, -0.6030), (0.1652, -0.6095), (0.1640, -0.6110), (0.1660, -0.6135), (0.1674, -0.6230), (0.1664, -0.6325), (0.1644, -0.6350),
                             (0.1640, -0.6400), (0.1610, -0.6425), (0.1605, -0.6450), (0.1570, -0.6475), (0.1500, -0.6570), (0.1364, -0.6700), (0.1220, -0.6830), (0.1080, -0.6915), (0.1000, -0.6950), (0.0970, -0.6975), (0.0990, -0.7010), (0.0990, -0.7045), (0.0940, -0.7075), (0.0920, -0.7110), (0.0950, -0.7140), (0.0950, -0.7215), (0.0900, -0.7245), (0.0600, -0.7255)], NICKEL, segments=52, role="dynamic"); smooth(motor, 32); parts = [motor]
    for i in range(20):                                     # dark air slots on the tapered underside
        a = 2 * math.pi * (i + 0.5) / 20; s = 0.0190; v = [(math.cos(q) * 0.0062, math.sin(q) * 0.0062 + math.copysign(s - 0.0062, math.sin(q))) for q in (2 * math.pi * (k + 0.5) / 12 for k in range(12))]; bm = bmesh.new(); vs = [bm.verts.new((x, y, 0.0006)) for x, y in v]; vb = [bm.verts.new((x, y, -0.002)) for x, y in v]; bm.faces.new(vs)
        for k in range(12): bm.faces.new((vb[k], vb[(k + 1) % 12], vs[(k + 1) % 12], vs[k]))
        me = bpy.data.meshes.new("slot"); bm.to_mesh(me); bm.free(); o = add("slot", me, "rubber-black", role="dynamic"); smooth(o, 20)
        p1, p2 = Vector((0.1500, 0, -0.6570)), Vector((0.1220, 0, -0.6830)); t = (p2 - p1).normalized(); out = Vector((-t.z, 0, t.x)) * -1; out = out if out.z < 0 else -out; side = t.cross(out); m = Matrix((side, t, out)).transposed().to_4x4(); m.translation = (p1 + p2) / 2 + out * 0.0008; o.data.transform(Matrix.Rotation(a, 4, "Z") @ m); parts.append(o)
    for i in range(BLADES):
        for o in [blade(i)] + arm(): o.data.transform(Matrix.Rotation(2 * math.pi * i / BLADES + 0.3, 4, "Z")); parts.append(o)
    fuse("spin", parts)
