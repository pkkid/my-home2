"""Ceiling fan on a flat ceiling: a dark bronze drum on a short rod, five walnut blades with clipped corners on open, leaf-shaped irons of old brass, and
four frosted bells with a flared square lip on short arms. Origin: where the rod meets the ceiling. Everything that turns is one object, `spin`."""
from bl.common import *
from lightkit import *
BRONZE, IRON, BLADE, GLASS = "paint-bronze-satin", "metal-brass-antique", "wood-chestnut-dark", "glass-frosted-cream"
Z, BLADES, TILT, TIP = -.290, 5, -12, .650


def blade(i):
    """Seen from above: a rounded root, sides that widen a little, and a tip with two clipped corners."""
    root = .182; w = lambda r: .0500 + .0150 * math.sin(math.pi / 2 * min(1, (r - root) / .38)); a = TIP - .034
    half = [(root, 0), (root + .0008, .016), (root + .0040, .030), (root + .0105, .0415), (root + .0200, w(root + .02))] + [(root + .02 + (a - root - .02) * k / 6, w(root + .02 + (a - root - .02) * k / 6)) for k in range(1, 6)]
    half += [(a - .004, w(a)), (a + .001, w(a) - .0012), (a + .005, w(a) - .0050), (TIP - .006, .0375), (TIP - .0018, .0325), (TIP, .0265), (TIP, 0)]
    ring = half + [(r, -y) for r, y in half[-2:0:-1]]; T, c = .0062, .0014; su, sv = material_spec(BLADE)["size_m"]; cx = .42; inset = lambda k: [(cx + (r - cx) * (1 - k / .235), y * (1 - k / .062)) for r, y in ring]
    bm = bmesh.new(); L = [[bm.verts.new((x, y, z)) for x, y in inset(k)] for k, z in ((c, -T / 2), (c * .3, -T / 2 + c * .3), (0, -T / 2 + c), (0, T / 2 - c), (c, T / 2))]; n = len(ring); m = len(half)
    for a_, b in zip(L, L[1:]):
        for j in range(n): bm.faces.new((a_[j], a_[(j + 1) % n], b[(j + 1) % n], b[j]))
    for R in (L[0], L[-1]):
        for j in range(m - 1): q = list(dict.fromkeys([R[j], R[j + 1], R[(n - j - 1) % n], R[(n - j) % n]])); bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops: v = l.vert.co; l[uv].uv = ((v.x + .37 * i) / su, (v.y + v.z * (abs(f.normal.z) < .5) + .19 * i) / sv)
    me = bpy.data.meshes.new("blade"); bm.to_mesh(me); bm.free(); o = add("blade", me, BLADE, role="dynamic"); harden(o, 40); o.data.transform(Matrix.Translation((0, 0, Z)) @ Matrix.Rotation(math.radians(TILT), 4, "X")); return o


def bar(name, pts, sizes, closed=False, n=8):
    """A flat, soft-edged bar along points: sizes are (width, thickness)."""
    P = [Vector(p) for p in pts]; m = len(P); bm = bmesh.new(); loops = []
    for i, p in enumerate(P):
        a, b = (P[(i - 1) % m], P[(i + 1) % m]) if closed else (P[max(i - 1, 0)], P[min(i + 1, m - 1)]); t = (b - a).normalized(); y = t.cross(Vector((0, 0, 1))).normalized(); z = y.cross(t); w, h = sizes[i % len(sizes)]
        loops.append([bm.verts.new(p + y * w / 2 * math.copysign(abs(math.cos(q)) ** .7, math.cos(q)) + z * h / 2 * math.copysign(abs(math.sin(q)) ** .7, math.sin(q))) for q in (2 * math.pi * (k + .5) / n for k in range(n))])
    for i in range(m if closed else m - 1):
        a, b = loops[i], loops[(i + 1) % m]
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if not closed: bm.faces.new(loops[0]); bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, IRON, role="dynamic"); smooth(o, 60); return o


def iron():
    """A curved neck from the motor that opens into a long pointed leaf under the blade, with a rib to carry the screws."""
    tilt = Matrix.Translation((0, 0, Z - .0068)) @ Matrix.Rotation(math.radians(TILT), 4, "X")
    neck = bar("neck", [(.066, 0, -.2660), (.090, 0, -.2672), (.112, 0, -.2740), (.130, 0, -.2850), (.146, 0, -.2930), (.160, 0, -.2968)], [(.034, .007), (.030, .008), (.021, .010), (.016, .011), (.015, .010), (.017, .007)])
    half = [(.156, .0045), (.166, .0110), (.182, .0190), (.202, .0245), (.224, .0262), (.246, .0240), (.268, .0185), (.288, .0110), (.303, .0040)]; loop = half + [(x, -y) for x, y in half[::-1]]; ring = bar("leaf", [(x, y, 0) for x, y in loop], [(.0085, .0070)], closed=True); ring.data.transform(tilt); parts = [neck, ring]
    tip = lathe("tip", [(0, -.0050), (.0036, -.0044), (.0050, -.0020), (.0050, .0030)], IRON, segments=12, role="dynamic"); tip.data.transform(tilt @ Matrix.Translation((.3055, 0, 0))); parts.append(tip)
    for x, y in ((.206, .0236), (.250, .0215)):
        c = bar("cross", [(x, -y, .0008), (x, y, .0008)], [(.0115, .0042)]); c.data.transform(tilt); parts.append(c)
        s = lathe("screw", [(0, -.0052), (.0034, -.0046), (.0046, -.0026), (.0046, 0)], IRON, segments=10, role="dynamic"); s.data.transform(tilt @ Matrix.Translation((x, 0, 0))); parts.append(s)
    return parts


def bell(name, at, way):
    """One glass: round at the neck, a full belly, and a lip that flares into a soft square."""
    prof = [(.0000, .0205, 0), (.0040, .0212, 0), (.0100, .0250, 0), (.0200, .0350, .02), (.0330, .0452, .06), (.0500, .0522, .13), (.0720, .0549, .29), (.0920, .0565, .52), (.1030, .0600, .68), (.1110, .0650, .82), (.1160, .0692, .9), (.1185, .0712, .94)]
    n = 32; rows = []
    for z, r, sq in prof:                                   # sq turns the circle into a rounded square whose corners reach farther out
        row = []
        for k in range(n):
            a = 2 * math.pi * k / n; c = max(abs(math.cos(a)), abs(math.sin(a))); q = 1 + sq * .15 * ((1 / c - 1) / .4142) ** 1.15 - sq * .045; row.append((r * q * math.cos(a), -r * q * math.sin(a), z + sq * .0026 * math.cos(4 * a + math.pi)))
        rows.append(row)
    o = shell(name, rows, GLASS, thick=.0030, wrap=True, angle=60); return place(o, at, way)


def build():
    # ---- parts that stay still
    canopy = turned("canopy", [(.0660, 0), (.0705, -.0004), (.0720, -.0030), (.0715, -.0070), (.0690, -.0095), (.0680, -.0130), (.0655, -.0230), (.0590, -.0340), (.0490, -.0430), (.0370, -.0490), (.0270, -.0520), (.0230, -.0545), (.0215, -.0580), (.0190, -.0605), (.0120, -.0615)], BRONZE, segments=44, role="shell"); smooth(canopy, 32)
    rodd = turned("rod", [(.0112, -.056), (.0112, -.112)], BRONZE, segments=20, role="shell"); fixed = [canopy, rodd]
    kit = turned("kit", [(.0560, -.2700), (.0588, -.2716), (.0588, -.2742), (.0530, -.2780), (.0500, -.2835), (.0495, -.3180), (.0535, -.3213), (.0535, -.3245), (.0510, -.3262), (.0480, -.3300), (.0440, -.3420), (.0360, -.3520), (.0250, -.3590), (.0170, -.3620), (.0150, -.3640), (.0165, -.3665), (.0165, -.3700), (.0130, -.3730), (.0080, -.3750), (.0070, -.3775), (.0085, -.3800), (.0085, -.3830), (.0060, -.3860), (0, -.3868)], BRONZE, segments=36, role="shell"); smooth(kit, 32); fixed.append(kit)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2 + .25; d = Vector((math.cos(a), math.sin(a), 0)); way = (d * math.sin(math.radians(50)) - Vector((0, 0, math.cos(math.radians(50))))).normalized(); up = Vector((0, 0, 1)); hold = d * .0690 + up * -.3290
        arm = rod("arm", [d * .040 + up * -.310, d * .054 + up * -.3125, d * .062 + up * -.3190, hold], [.0085, .0080, .0085, .0095], BRONZE, segments=12); cup = lathe("cup", [(0, -.010), (.0110, -.0095), (.0170, -.0060), (.0240, -.0010), (.0262, .0020), (.0268, .0060), (.0262, .0100), (.0240, .0102), (.0225, .0060), (.0160, .0020), (0, .0018)], BRONZE, segments=28, role="dynamic"); smooth(cup, 35); place(cup, hold, way); fixed += [arm, cup]
        for k in range(3):                                  # thumb screws that hold the glass
            t = 2 * math.pi * k / 3 + .5; s = lathe("thumb", [(.0014, 0), (.0014, .0030), (.0034, .0034), (.0038, .0055), (.0030, .0078), (0, .0082)], BRONZE, segments=8, role="dynamic"); q = way.to_track_quat("Z", "Y"); v = q @ Vector((math.cos(t), math.sin(t), 0)); place(s, hold + way * .0070 + v * .0262, v); fixed.append(s)
        bell(f"glass-{i + 1}", hold + way * .0035, way); sock = lathe("socket", [(0, .0015), (.0140, .0015), (.0150, .0040), (.0150, .0250), (.0125, .0262)], "plastic-white", segments=18, role="dynamic"); fixed.append(place(sock, hold, way)); bulb(f"bulb-{i + 1}", hold + way * .0275, way, size=.74, segments=14)
    fuse("fan-fixed", fixed)
    # ---- parts that turn
    motor = turned("motor", [(.0115, -.1000), (.0230, -.1010), (.0260, -.1040), (.0265, -.1090), (.0300, -.1120), (.0520, -.1145), (.0760, -.1190), (.0930, -.1270), (.1025, -.1380), (.1060, -.1500), (.1068, -.1530), (.1066, -.1570), (.1050, -.1590), (.1050, -.2140), (.1066, -.2160), (.1068, -.2200), (.1054, -.2225), (.1000, -.2235)], BRONZE, segments=52, role="dynamic"); smooth(motor, 32); parts = [motor]
    girdle = turned("girdle", [(.1000, -.2230), (.1020, -.2245), (.1025, -.2280), (.1005, -.2305), (.0985, -.2350), (.0950, -.2430), (.0900, -.2500), (.0890, -.2520), (.0905, -.2540), (.0900, -.2570), (.0860, -.2590), (.0740, -.2620), (.0560, -.2630)], IRON, segments=52, role="dynamic"); smooth(girdle, 32); parts.append(girdle)
    hub = turned("hub", [(.0720, -.2610), (.0730, -.2640), (.0725, -.2680), (.0690, -.2700), (.0540, -.2705)], BRONZE, segments=40, role="dynamic"); smooth(hub, 32); parts.append(hub)
    for i in range(22):                                     # dark air slots around the drum
        a = 2 * math.pi * i / 22; s = [(math.cos(q) * .0040, math.sin(q) * .0040 + math.copysign(.0120, math.sin(q))) for q in (2 * math.pi * (k + .5) / 10 for k in range(10))]; bm = bmesh.new(); f = bm.faces.new([bm.verts.new((.1056, y, z - .1870)) for y, z in s]); f.normal_update()
        if f.normal.x < 0: f.normal_flip()
        me = bpy.data.meshes.new("slot"); bm.to_mesh(me); bm.free(); o = add("slot", me, "rubber-black", role="dynamic"); world_uv(o); o.data.transform(Matrix.Rotation(a, 4, "Z")); parts.append(o)
    for i in range(BLADES):
        for o in [blade(i)] + iron(): o.data.transform(Matrix.Rotation(2 * math.pi * i / BLADES + .3, 4, "Z")); parts.append(o)
    fuse("spin", parts)
