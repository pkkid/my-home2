"""Bottom-freezer refrigerator: one tall bowed steel door with a long curved handle, a freezer drawer with a wide curved handle, gray textured sides.
Both compartments are modeled inside. The door hangs on the right as you face it."""
from appliance import *
L, SIDE, GASKET = "plastic-liner-white", "enamel-gray-textured", "plastic-silver-gray"
W, CASE, BACK = 0.4435, -0.318, 0.378


def bow(p, y0=-0.362, deep=0.036):
    """Pushes the front of a door out into its curve. Only points in front of y0 move."""
    if p.y > y0 + 0.004: return p
    k = 1 - (p.x / 0.4435) ** 2; return Vector((p.x, p.y - deep * k ** 0.9 if k > 0 else p.y, p.z))


def leaf(name, z0, z1, liner):
    """Steel skin around a white inner door. The front is cut into columns, so the bow is smooth."""
    e = [(0.0, -0.330), (0.0, -0.356), (0.0012, -0.3598), (0.0040, -0.3620)]; n = 25; xs = lambda d: [-W + d + (2 * W - 2 * d) * (0.5 - 0.5 * math.cos(math.pi * i / (n - 1))) * 1.0 for i in range(n)]
    ringz = lambda d, y: [Vector((x, y, z0 + d)) for x in xs(d)] + [Vector((x, y, z1 - d)) for x in reversed(xs(d))]
    bm = bmesh.new(); rows = [[bm.verts.new(bow(p, y0=-0.3585)) for p in ringz(d, y)] for d, y in e]; m = 2 * n
    for a, b in zip(rows, rows[1:]):
        for i in range(m): bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    f = rows[-1]
    for i in range(n - 1): bm.faces.new((f[i], f[i + 1], f[m - 2 - i], f[m - 1 - i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("skin"); bm.to_mesh(me); bm.free(); o = add("skin", me, STEEL_V); smooth(o, 28)
    fix = [None] * len(me.loops)                                # the face gets the exact normals of the curve, so highlights run straight
    for p in me.polygons:
        big = p.area > 0.008 and abs(p.normal.y) > 0.8
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; h = 0.002; g = lambda x: 0.036 * max(1e-6, 1 - (x / 0.4435) ** 2) ** 0.9; s = (g(v.x + h) - g(v.x - h)) / (2 * h) if abs(v.x) < W - 0.01 else math.copysign(0.32, -v.x); fix[li] = Vector((-s, -1, 0)).normalized() if big else (0, 0, 0)
    me.normals_split_custom_set(fix); world_uv(o); return o


def bin_(x0, x1, y0, y1, z, h):
    """A door bin: a white tray with a low lip, a clear front, and a white bar along the top. The clear sheet faces away from the door."""
    r = lambda d, zz, k=0.018: (x0 + d, x1 - d, y0, y1 - d, (0.002, 0.002, k, k), zz); t = 0.003; low = z + 0.026
    tray = loft("tray", [r(0.006, z), r(0.0015, z + 0.002), r(0, z + 0.008), r(0, low - 0.001), r(0.0008, low), r(t - 0.0006, low), r(t, low - 0.001), r(t, z + 0.007), r(0.008, z + 0.0035)], L, plane="xy", k=4)
    rim = loft("rim", [r(0.0, z + h - 0.010), r(0, z + h - 0.001), r(0.001, z + h), r(0.006, z + h), r(0.007, z + h - 0.001), r(0.007, z + h - 0.010)], L, plane="xy", k=4, closed=True)
    line = [Vector((x0 + 0.0022, y0 + 0.004, 0))] + [Vector((a, b, 0)) for a, b in rr(x0 + 0.0022, x1 - 0.0022, y0, y1 - 0.0022, (0.0, 0.0, 0.016, 0.016), 4)[10:20]][::-1] + [Vector((x1 - 0.0022, y0 + 0.004, 0))]
    line = sorted(line, key=lambda p: (math.atan2(p.y - y0 - 0.003, p.x - (x0 + x1) / 2)), reverse=True); n = len(line); me = bpy.data.meshes.new("clear")
    me.from_pydata([p + Vector((0, 0, low - 0.004)) for p in line] + [p + Vector((0, 0, z + h - 0.004)) for p in line], [], [(i + 1, i, n + i, n + i + 1) for i in range(n - 1)]); c = add("clear", me, "plastic-clear-gray", role="glass"); smooth(c, 40); world_uv(c)
    if c.data.polygons[(n - 1) // 2].normal.y < 0: c.data.flip_normals()
    return tray, rim, c


def crisper(x0, x1, z0, z1, y0, y1):
    """A white drawer with a clear front and a solid lip to pull."""
    r = lambda d, z: (x0 + d, x1 - d, y0 + d, y1 - d, 0.014, z); t = 0.003
    tub = loft("tub", [r(0.012, z0), r(0.008, z0 + 0.004), r(0.004, z1 - 0.004), r(0, z1), r(0.004, z1), r(0.004 + t, z1 - 0.005), r(0.008 + t, z0 + 0.007), r(0.016, z0 + 0.0035)], L, plane="xy", k=3)
    cut(tub, (x0 + 0.034, y0 - 0.02, z0 + 0.030), (x1 - 0.034, y0 + 0.03, z1 - 0.030)); world_uv(tub)
    clear = pane(x0 + 0.030, x1 - 0.030, z0 + 0.026, z1 - 0.024, y0 + 0.0075, "plastic-clear-gray")
    lip = sweep("lip", [(x0 + 0.004, y0 - 0.002, z1 - 0.014), (x1 - 0.004, y0 - 0.002, z1 - 0.014)], [(0.000, -0.018), (0.004, -0.016), (0.012, 0.004), (0.012, 0.012), (0.004, 0.014), (0.0, 0.013)], L, angle=40); return clear, tub, lip


def handle(line, w, t, up, taper=0.25):
    """A broad curved bar that thins out where it meets the door."""
    s = rr(-w / 2, w / 2, -t / 2, t / 2, t * 0.47, 4); return sweep("handle", path(line, 7), s if up else [(b, a) for a, b in s], STEEL_V if up else STEEL, up=(1, 0, 0) if up else (0, 0, 1), hard=False, angle=60, scale=lambda q: 1 - taper * abs(2 * q - 1) ** 6)


def build():
    # Case, with two lined compartments
    u = lambda y, d=0, r=0.022: (-0.392 + d, 0.392 - d, 0.688 + d, 1.632 - d, r, y); z = lambda y, d=0, r=0.022: (-0.392 + d, 0.392 - d, 0.105 + d, 0.600 - d, r, y)
    H = 1.672; case = []
    for s in (-1, 1): case.append(solid("side", s * W, s * (W - 0.012), 0.022, H, CASE + 0.002, BACK, SIDE, r=0.002, e=0.0012))
    case += [solid("top", -W + 0.0118, W - 0.0118, H - 0.012, H, CASE + 0.002, BACK, SIDE, r=0.001, e=0.0012), solid("rear", -W + 0.0118, W - 0.0118, 0.03, H - 0.0118, BACK - 0.002, BACK, SIDE, r=0.001, e=0.0004)]
    front = lambda lo, hi, y=CASE: (-W + 0.0117, W - 0.0117, lo, hi, 0.001, y)
    case.append(loft("upper", [front(0.644, H - 0.0118, CASE + 0.004), front(0.644, H - 0.0118), u(CASE), u(CASE + 0.004, 0.003), u(0.255, 0.006), u(0.285, 0.022, 0.03)], [SIDE, L], mats=[0, 0, 1, 1, 1, 0, 1], caps=(False, True)))
    case.append(loft("lower", [front(0.030, 0.6442, CASE + 0.004), front(0.030, 0.6442), z(CASE), z(CASE + 0.004, 0.003), z(0.215, 0.006), z(0.245, 0.022, 0.03)], [SIDE, L], mats=[0, 0, 1, 1, 1, 0, 1], caps=(False, True)))
    case += [solid("grille", -W + 0.004, W - 0.004, 0.006, 0.050, -0.330, -0.312, "plastic-black-satin", r=0.003, e=0.0015)] + [solid("slot", -0.36, 0.36, 0.015 + q * 0.009, 0.0185 + q * 0.009, -0.3308, -0.3295, "rubber-black", r=0.0015, e=0.0003, k=1) for q in range(4)]
    case += [turn("foot", [(0.02, 0), (0.021, 0.003), (0.012, 0.005), (0.012, 0.024), (0, 0.024)], "rubber-black", (x, y, 0), segments=12) for x in (-0.38, 0.38) for y in (-0.27, 0.32)]
    case += [solid("hinge", 0.335, 0.440, H - 0.0005, H + 0.0145, -0.348, -0.235, SIDE, r=0.008, e=0.003, plane="xz")]
    # vents, light housing, shelf tracks, controls
    case += [solid("duct", -0.10, 0.10, 1.10, 1.59, 0.284, 0.268, L, r=0.012, e=0.005)] + [solid("slot", x - 0.028, x + 0.028, zz, zz + 0.005, 0.2672, 0.2690, "plastic-charcoal-shell", r=0.002, e=0.0003, k=1) for zz in (1.17, 1.182, 1.194, 1.40, 1.412, 1.424, 1.55, 1.562) for x in (-0.045, 0.045)]
    case += [solid("housing", -0.13, 0.13, 1.606, 1.6305, -0.185, 0.02, L, r=0.012, e=0.004), solid("control", -0.082, 0.082, 1.612, 1.6295, -0.262, -0.186, "plastic-silver-gray", r=0.004, e=0.002)] + [turn("dial", [(0.0, 0.0065), (0.0110, 0.0065), (0.0125, 0.0050), (0.0128, 0)], L, (x, -0.262, 1.6205), "-y", 20) for x in (-0.04, 0.04)]
    for s in (-1, 1): case += [solid("track", s * 0.3875, s * 0.3795, zz - 0.012, zz - 0.004, -0.25, 0.245, L, r=0.003, e=0.002, k=2) for zz in (1.405, 1.170, 0.962)]
    case += [solid("ice", -0.36, 0.36, 0.572, 0.586, 0.10, 0.215, L, r=0.004, e=0.002)] + [solid("slot", -0.16 + q * 0.04, -0.132 + q * 0.04, 0.40 + 0, 0.52, 0.2375, 0.2395, "plastic-charcoal-shell", r=0.002, e=0.0003, k=1) for q in range(9)]
    together("case", case)
    l = solid("light", -0.100, 0.100, -0.165, 0.0, 1.6065, 1.6035, "bulb-warm", r=0.012, e=0.0015, plane="xy", role="light"); l["lamp"] = "inside"
    l = solid("light-freezer", -0.05, 0.05, -0.16, -0.10, 0.5945, 0.5905, "bulb-warm", r=0.008, e=0.0015, plane="xy", role="light"); l["lamp"] = "inside"
    # Glass shelves in white frames: two half shelves above, a full one, and the cover over the crispers
    trims, glass = [], []
    def shelf(x0, x1, zz, y0=-0.215, y1=0.235):
        f = lambda d, c: (x0 + d, x1 - d, y0 + d, y1 - d, 0.008, c); trims.append(loft("frame", [f(0.0015, zz - 0.013), f(0, zz - 0.0115), f(0, zz - 0.001), f(0.0012, zz + 0.0012), f(0.010, zz + 0.0012), f(0.0125, zz), f(0.0125, zz - 0.013)], L, plane="xy", closed=True))
        g = quad("glass", [(x0 + 0.0125, y0 + 0.0125, zz - 0.0004), (x1 - 0.0125, y0 + 0.0125, zz - 0.0004), (x1 - 0.0125, y1 - 0.0125, zz - 0.0004), (x0 + 0.0125, y1 - 0.0125, zz - 0.0004)], GLASS, role="glass"); world_uv(g); glass.append(g)
        trims.append(solid("nose", x0 + 0.002, x1 - 0.002, zz - 0.0145, zz + 0.0022, y0 - 0.0045, y0 + 0.004, "metal-aluminum-satin", r=0.003, e=0.002, k=3))
    shelf(-0.378, 0.378, 1.405); shelf(-0.378, 0.378, 1.170); shelf(-0.378, 0.378, 0.962)
    trims.append(solid("divider", -0.006, 0.006, 0.712, 0.9485, -0.20, 0.235, L, r=0.003, e=0.002))
    for a, b in ((-0.372, -0.010), (0.010, 0.372)): bx, tub, lip = crisper(a, b, 0.716, 0.938, -0.205, 0.215); glass.append(bx); trims += [tub, lip]
    together("shelves", trims, "dynamic"); together("shelves-glass", glass, "glass")
    # Upper door with its liner, three bins and a butter shelf
    z0, z1 = 0.6475, 1.690; HX = (0.4235, -0.336, 1.16); d = [leaf("skin", z0, z1, True)]; yb = -0.3262
    R = lambda a, y, r=0.02: (-W + 0.0006 + a, W - 0.0006 - a, z0 + 0.0006 + a, z1 - 0.0006 - a, r, y)
    d.append(loft("liner", [R(0, -0.3305, 0.004), R(0, yb - 0.001, 0.004), R(0.002, yb, 0.004), R(0.062, yb, 0.02), R(0.066, yb + 0.004, 0.02), R(0.073, yb + 0.040, 0.02), R(0.078, yb + 0.044, 0.02), R(0.088, yb + 0.044, 0.02), R(0.093, yb + 0.040, 0.02), R(0.100, yb + 0.001, 0.02), R(0.112, yb - 0.004, 0.02)], L, caps=(False, True)))
    d.append(loft("seal", [R(0.012, yb + 0.0003), R(0.013, yb + 0.0065), R(0.018, yb + 0.0078), R(0.025, yb + 0.0065), R(0.0265, yb + 0.0003)], GASKET, caps=(False, False), hard=False, angle=80))
    bins = [bin_(-0.338, 0.338, yb + 0.0025, yb + 0.112, zz, h) for zz, h in ((0.775, 0.095), (1.035, 0.085), (1.290, 0.080))]
    d += [q for b in bins for q in b[:2]]; bins = [b[2] for b in bins]
    for zz in (0.775, 1.035, 1.290): d += [solid("boss", s * 0.3385, s * 0.3495, zz + 0.012, zz + 0.055, yb + 0.004, yb + 0.05, L, r=0.004, e=0.002) for s in (-1, 1)]
    d.append(solid("butter", -0.336, -0.04, 1.500, 1.508, yb + 0.002, yb + 0.095, L, r=0.003, e=0.0018)); d.append(solid("lid", -0.336, -0.04, 1.509, 1.578, yb + 0.090, yb + 0.096, L, r=0.012, e=0.002))
    d += [solid("cheek", x0, x0 + 0.004, 1.5085, 1.575, yb + 0.002, yb + 0.091, L, r=0.006, e=0.001) for x0 in (-0.336, -0.044)]
    hx = -0.352; y = lambda x: -0.362 - 0.036 * (1 - (x / 0.4435) ** 2) ** 0.9; f = y(hx)
    d.append(handle([(hx, f + 0.004, 0.716), (hx, f - 0.016, 0.738), (hx, f - 0.034, 0.800), (hx, f - 0.047, 0.95), (hx, f - 0.052, 1.16), (hx, f - 0.047, 1.37), (hx, f - 0.034, 1.52), (hx, f - 0.016, 1.582), (hx, f + 0.004, 1.604)], 0.036, 0.0145, True))
    pivot(together("door", d), HX); pivot(together("door-bins", bins, "glass"), HX, "glass")
    # Freezer drawer: front, liner, and a white wire basket that comes out with it
    z0, z1 = 0.0535, 0.6405; d = [leaf("skin", z0, z1, False)]
    R = lambda a, y, r=0.02: (-W + 0.0006 + a, W - 0.0006 - a, z0 + 0.0006 + a, z1 - 0.0006 - a, r, y)
    d.append(loft("liner", [R(0, -0.3305, 0.004), R(0, yb - 0.001, 0.004), R(0.002, yb, 0.004), R(0.062, yb, 0.02), R(0.066, yb + 0.004, 0.02), R(0.072, yb + 0.020, 0.02), R(0.078, yb + 0.024, 0.02)], L, caps=(False, True)))
    d.append(loft("seal", [R(0.012, yb + 0.0003), R(0.013, yb + 0.0065), R(0.018, yb + 0.0078), R(0.025, yb + 0.0065), R(0.0265, yb + 0.0003)], GASKET, caps=(False, False), hard=False, angle=80))
    P = [(-0.345, 0.0), (-0.336, -0.022), (-0.300, -0.036), (-0.18, -0.043), (0, -0.046), (0.18, -0.043), (0.300, -0.036), (0.336, -0.022), (0.345, 0.0)]; d.append(handle([(x, y(x) + q + (0.004 if abs(x) > 0.34 else 0), 0.552) for x, q in P], 0.036, 0.0145, False))
    x0, x1, y0, y1, b0, b1 = -0.352, 0.352, -0.290, 0.175, 0.150, 0.400; wc = "vinyl-white"; k = 0.030
    loop = lambda zz, q: rounded([(x0 + q, y0 + q, zz), (x1 - q, y0 + q, zz), (x1 - q, y1 - q, zz), (x0 + q, y1 - q, zz)], 0.03, 4, closed=True)
    d += [wire("rim", loop(b1, 0), 0.0033, wc, closed=True), wire("rim", loop(b1 - 0.10, 0.010), 0.0024, wc, closed=True), wire("rim", loop(b0 + 0.03, 0.017), 0.0024, wc, closed=True)]
    for i in range(23): x = x0 + 0.045 + i * (x1 - x0 - 0.09) / 22; d.append(wire("w", rounded([(x, y0, b1), (x, y0 + 0.02, b0), (x, y1 - 0.02, b0), (x, y1, b1)], 0.025, 3), 0.0015, wc))
    for i in range(14): yy = y0 + 0.045 + i * (y1 - y0 - 0.09) / 13; d.append(wire("w", rounded([(x0, yy, b1), (x0 + 0.02, yy, b0 - 0.0028), (x1 - 0.02, yy, b0 - 0.0028), (x1, yy, b1)], 0.025, 3), 0.0015, wc, up=(0, 1, 0)))
    for s in (-1, 1): d += [solid("rail", s * 0.3575, s * 0.3695, 0.392, 0.408, yb + 0.02, y1, "metal-aluminum-satin", r=0.002, e=0.001, k=1), solid("bracket", s * 0.349, s * 0.360, 0.396, 0.404, y0 + 0.02, y0 + 0.06, "metal-aluminum-satin", r=0.002, e=0.001, k=1)]
    pivot(together("freezer-drawer", d), (0, -0.330, 0.347))
