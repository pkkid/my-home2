"""Swing set of 4x4 and 4x6 lumber: two leaning A-frames, blue gusset brackets, and everything that hangs from the beam, each on its own pivot."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from kit import *

WOOD, STEEL, BLUE = "lumber-treated-tan", "steel-galvanized", "paint-bracket-blue"
Z0, Z1, B = 2.160, 2.300, 0.0445                              # underside and top of the beam, half its thickness
FRAMES = (-1.22, 2.60); LEAN = (1.0 - B) / Z0


def frame(x, side, seed):
    parts = []; t = 0.089 * math.sqrt(1 + LEAN * LEAN); inner = lambda z: -(B + (Z0 - z) * LEAN) + t
    for s in (-1, 1):                                          # each leg is cut level at both ends and plumb where it meets the other one
        z = Z0 - (t - B) / LEAN; leg = prism("leg", [(B * s, Z0 - 0.001), (1.0 * s, 0), ((1.0 - t) * s, 0), (0.001 * s, z), (0.001 * s, Z0 - 0.001)], x - B, x + B, "x", WOOD, 0.006); parts.append(wood(leg, (0, s * LEAN, -1), seed + s))
    z = 0.64; y = B + (Z0 - z) * LEAN + 0.035; o = x + side * B; parts.append(lumber("rail", (o, -y, z - 0.07), (o + side * 0.038, y, z + 0.07), WOOD, "y", seed + 5, 0.004))
    for s in (-1, 1):
        for dz in (-0.03, 0.03): parts.append(bolt((o + side * 0.038, s * (B + (Z0 - z) * LEAN - 0.048 + dz * 0.4), z + dz), (side, 0, 0), 0.008))
    return parts


def bracket(x, way):
    """Two blue steel gussets per frame. Each is folded along the lower edge of the beam: the upper half lies on the beam, the lower half on the leg."""
    parts = []; up = [(0.0, 0.0), (0.180, 0.130), (0.388, 0.130), (0.245, 0.0)]; low = [(0.0, 0.0), (0.245, 0.0), (0.024, -0.205), (0.0, -0.205)]; th = 0.0045; n = Vector((0, -1, LEAN)).normalized() ; d = Vector((0, -LEAN, -1)).normalized()
    def sheet(poly, at, out, bend, s):                        # corners of a flat sheet; at: maps (a, b) to space, out: its outside
        front = [at(a, b) + out * th for a, b in poly]; back = [at(a, b) + out * 0.0004 for a, b in poly]; k = len(poly); V = front + back; F = [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
        return mesh_from("gusset", V, F, BLUE, fix=True, angle=30)
    for s in (-1, 1):                                          # front and back
        flip = Vector((1, -s, 1)); X0 = x - way * 0.052; c = lambda p: Vector((p.x, p.y * -s, p.z))
        fold = Vector((0, -B, Z0)); parts.append(sheet(up, lambda a, b: c(Vector((X0 + way * a, -B, Z0 + b))), c(Vector((0, -1, 0))), 0, s)); parts.append(sheet(low, lambda a, b: c(Vector((X0 + way * a, 0, 0)) + fold + d * -b), c(n), 0, s))
        for a, b in ((0.186, 0.114), (0.345, 0.114)): parts.append(bolt(c(Vector((X0 + way * a, -B - th, Z0 + b))), c(Vector((0, -1, 0))), 0.0085, hexagon=False))
        for a, b in ((0.028, -0.020), (0.022, -0.178)): parts.append(bolt(c(Vector((X0 + way * a, 0, 0)) + fold + d * -b + n * th), c(n), 0.0085, hexagon=False))
    e = x - way * B; q = 0.115; g = B + 0.0045; parts.append(prism("flange", [(-g, Z0 - 0.0003), (g, Z0 - 0.0003), (g + q * LEAN, Z0 - q), (-g - q * LEAN, Z0 - q)], e - way * 0.0045, e - way * 0.0003, "x", BLUE, 0.0008, 1))
    for w in (-1, 1): parts.append(bolt((e - way * 0.0045, w * 0.062, Z0 - 0.080), (-way, 0, 0), 0.0075, hexagon=False))
    parts.append(box("saddle", (x - 0.052, -B - 0.002, Z0 - 0.004), (x + 0.052, B + 0.002, Z0 - 0.0002), BLUE, bevel=0.001)); return parts


def hook(x, y=0.0, z=Z0):
    """A ductile hanger under the beam: a small plate, a bolt, and an open loop. The loop's lowest point is the pivot."""
    parts = [box("pad", (x - 0.030, y - 0.014, z - 0.004), (x + 0.030, y + 0.014, z - 0.0002), STEEL, bevel=0.0008)]
    for s in (-1, 1): parts.append(bolt((x + s * 0.022, y, z - 0.004), (0, 0, -1), 0.0055, washer=False))
    ring = [Vector((x + 0.0165 * math.cos(a), y, z - 0.020 + 0.0165 * math.sin(a))) for a in (2 * math.pi * k / 12 for k in range(12))]; parts.append(pipe("loop", ring, 0.0036, STEEL, 6, closed=True)); return parts
LOOP = 0.0365


def carabiner(x, z, mat=STEEL, h=0.052):
    """A spring link standing upright, its top at z."""
    r = 0.0033; w = 0.012; line = round_corners([(x - w, 0, z - r), (x + w, 0, z - r), (x + w * 0.72, 0, z - h + r), (x - w * 0.72, 0, z - h + r)], 0.010, 3, closed=True); return pipe("clip", line, r, mat, 6, role="dynamic", closed=True)


def ring_handle(name, x, mat):
    top = Z0 - LOOP + 0.004; parts = [chain("c", (x, 0, top), (x, 0, top - 0.17), STEEL)]; z = top - 0.166; parts.append(carabiner(x, z)); z -= 0.046
    eye = [Vector((x + 0.010 * math.cos(a), 0, z - 0.010 + 0.012 * math.sin(a))) for a in (2 * math.pi * k / 10 for k in range(10))]; parts.append(pipe("eye", eye, 0.003, STEEL, 6, role="dynamic", closed=True)); z -= 0.020; line = []
    for i, (zz, r) in enumerate(((0, 0.004), (-0.004, 0.0105), (-0.012, 0.0115), (-0.092, 0.0115), (-0.100, 0.0085), (-0.108, 0.006), (-0.150, 0.006), (-0.158, 0.0085), (-0.166, 0.0115), (-0.238, 0.0115), (-0.246, 0.0105), (-0.250, 0.004))): line.append((r, z + zz))
    parts.append(shift(lathe("sleeve", line[::-1], mat, segments=12, role="dynamic"), (x, 0, 0))); z -= 0.244; R = 0.076; c = z - 0.155; a0 = 28
    wire = [Vector((x, 0, z))] + [Vector((x + R * math.cos(math.radians(a)), 0, c + R * math.sin(math.radians(a)))) for a in range(a0, a0 - 237, -13)]; wire = round_corners([wire[0] + Vector((-0.002, 0, 0)), *wire[1:], wire[0] + Vector((0.002, 0, 0))], 0.012, 2)
    parts.append(pipe("wire", wire, 0.0042, STEEL, 7, role="dynamic")); arc = [(x + R * math.cos(math.radians(a)), 0, c + R * math.sin(math.radians(a))) for a in [12 - k * 204 / 24 for k in range(25)]]
    grip = [0.0130] * 25; grip[0] = grip[-1] = 0.0065; grip[1] = grip[-2] = 0.0118; parts.append(pipe("grip", arc, grip, mat, 12, role="dynamic", angle=70)); return hang(fuse(name, parts), (x, 0, top))


def trapeze(x0, x1):
    top = Z0 - LOOP + 0.004; z = 1.165; parts = []
    for x in (x0, x1): parts += [chain("c", (x, 0, top), (x, 0, top - 0.09), STEEL), carabiner(x, top - 0.086), chain("b", (x, 0, top - 0.130), (x, 0, z + 0.012), "plastic-blue-royal", wire=0.0031, width=0.0185)]
    a, b = x0 - 0.028, x1 + 0.028; bar = [(0.0, -0.0), (0.012, 0.0), (0.0155, 0.004), (0.0160, 0.010), (0.0145, 0.016), (0.0145, b - a - 0.016), (0.0160, b - a - 0.010), (0.0155, b - a - 0.004), (0.012, b - a), (0, b - a)]
    parts.append(shift(lathe("bar", bar, "plastic-sun-yellow", segments=16, role="dynamic"), (a, 0, z), Matrix.Rotation(math.pi / 2, 4, "Y"))); m = (x0 + x1) / 2; return hang(fuse("swing-trapeze", parts), (m, 0, top))


def belt(x0, x1):
    top = Z0 - LOOP + 0.004; parts = []; m = (x0 + x1) / 2; zt = 0.735; e = (x1 - x0) / 2; row = []; n = 22
    for k in range(n + 1): u = -1 + 2 * k / n; row.append((m + e * 0.93 * u * (1 - 0.10 * (1 - u * u)), 0.505 + 0.165 * abs(u) ** 2.3))
    V, F, T = [], [], []; w = 0.0725; t = 0.0065; cross = [(-w, 0.0), (-w + 0.004, t / 2), (-w * 0.5, t / 2), (0, t / 2), (w * 0.5, t / 2), (w - 0.004, t / 2), (w, 0), (w - 0.004, -t / 2), (0, -t / 2), (-w + 0.004, -t / 2)]; run = 0
    for k, (x, z) in enumerate(row):
        a, b = row[max(k - 1, 0)], row[min(k + 1, n)]; d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized(); nn = Vector((-d.z, 0, d.x)); u = abs(-1 + 2 * k / n); q = 1 - 0.18 * max(0, (u - 0.8) / 0.2) ** 2; run += math.dist(row[k - 1], (x, z)) if k else 0
        V += [Vector((x, y * q, z)) + nn * (h + 0.006 * (y / w) ** 2 * (1 - u) * -1) for y, h in cross]
    c = len(cross)
    for k in range(n):
        for j in range(c): i = (j + 1) % c; F.append((k * c + j, (k + 1) * c + j, (k + 1) * c + i, k * c + i))
    F += [tuple(range(c)), tuple(n * c + j for j in range(c))[::-1]]; o = mesh_from("strap", V, F, "rubber-belt-navy", role="dynamic", angle=50, fix=True); parts.append(o)
    for s, x in ((-1, x0), (1, x1)):
        ex, ez = row[0] if s < 0 else row[-1]; g = 0.055; tri = round_corners([(ex + s * 0.002, -g, ez - 0.006), (ex + s * 0.002, g, ez - 0.006), (x, 0, zt)], 0.012, 3, closed=True); parts.append(pipe("tri", tri, 0.0042, STEEL, 7, role="dynamic", closed=True))
        k = 2 if s < 0 else n - 2; a, b = row[k - 1], row[k + 1]; d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized(); nn = Vector((-d.z, 0, d.x))
        for y in (-0.030, 0.030):
            for q in (-1, 1): parts.append(shift(lathe("rivet", [(0, 0.0034), (0.0055, 0.0030), (0.0085, 0.0012), (0.009, -0.001)], STEEL, segments=12, role="dynamic"), Vector((row[k][0], y, row[k][1])) + nn * q * t / 2, (nn * q).to_track_quat("Z", "Y").to_matrix().to_4x4()))
        mid = 1.36; parts += [chain("c", (x, 0, top), (x, 0, mid), STEEL), chain("b", (x, 0, mid), (x, 0, zt - 0.004), "plastic-blue-royal", wire=0.0031, width=0.0185)]
    return hang(fuse("swing-belt", parts), (m, 0, top))


def plank(x0, x1):
    top = Z0 - LOOP + 0.004; m = (x0 + x1) / 2; z = 0.532; parts = [lumber("seat", (x0 - 0.045, -0.095, z - 0.028), (x1 + 0.045, 0.095, z), WOOD, "x", 77, 0.005, 3, role="dynamic")]; rope = "rope-jute"; r = 0.0055
    for x in (x0, x1):
        split = z + 0.115; thimble = [Vector((x, 0.0105 * math.sin(a), top - 0.010 + 0.0135 * math.cos(a))) for a in (2 * math.pi * k / 12 for k in range(12))]; parts.append(pipe("eye", thimble, r * 0.9, rope, 7, role="dynamic", closed=True))
        parts.append(pipe("rope", [(x, 0, top - 0.022), (x, 0, 1.4), (x, 0, 1.0), (x, 0, split)], r, rope, 8, role="dynamic"))
        for q in (1.60, split + 0.010): parts.append(shift(lathe("clip", [(0.004, -0.024), (0.0105, -0.023), (0.0115, -0.019), (0.0115, 0.019), (0.0105, 0.023), (0.004, 0.024)], "plastic-black-matte", segments=12, role="dynamic"), (x, 0, q)))
        parts.append(pipe("tail", [(x, 0.004, 1.58), (x + 0.007, 0.007, 1.54), (x + 0.010, 0.010, 1.46), (x + 0.009, 0.011, 1.40)], r * 0.95, rope, 7, role="dynamic"))
        for s in (-1, 1):
            parts.append(pipe("leg", spline([(x, s * 0.004, split - 0.004), (x, s * 0.030, split - 0.045), (x, s * 0.066, z + 0.012), (x, s * 0.070, z - 0.030)], 4), r * 0.95, rope, 7, role="dynamic"))
            parts.append(shift(lathe("knot", [(0.002, -0.027), (0.008, -0.025), (0.0125, -0.017), (0.0125, -0.008), (0.009, 0.0)], rope, segments=10, role="dynamic"), (x, s * 0.070, z - 0.0275)))
            parts.append(shift(lathe("hole", [(0.0085, 0.0009), (0.0072, 0.0003), (0.0, 0.0003)], "plastic-black-matte", segments=12, role="dynamic"), (x, s * 0.070, z)))
    return hang(fuse("swing-plank", parts), (m, 0, top))


def glider(xm, half, arm):
    """Blow-molded seat for two, back to back. It hangs from two short arms that lie across the beam."""
    blue = "plastic-blue-royal"; body = [oval("seat", [(0, y, z) for y, z in ((-0.43, 0.455), (-0.36, 0.450), (-0.27, 0.452), (-0.17, 0.455), (-0.07, 0.475), (0, 0.484), (0.07, 0.475), (0.17, 0.455), (0.27, 0.452), (0.36, 0.450), (0.43, 0.455))], [(0.10, 0.12), (0.15, 0.135), (0.215, 0.13), (0.235, 0.12), (0.20, 0.135), (0.175, 0.14), (0.20, 0.135), (0.235, 0.12), (0.215, 0.13), (0.15, 0.135), (0.10, 0.12)], X, 24, 2.5, blue)]
    for s in (-1, 1):
        body.append(oval("neck", [(0, s * y, z) for y, z in ((0.468, 0.185), (0.462, 0.24), (0.452, 0.34), (0.447, 0.46), (0.452, 0.56), (0.462, 0.66), (0.466, 0.76), (0.452, 0.85), (0.425, 0.905), (0.398, 0.930))], [(0.115, 0.095), (0.125, 0.105), (0.135, 0.115), (0.158, 0.135), (0.140, 0.125), (0.112, 0.108), (0.098, 0.094), (0.090, 0.082), (0.076, 0.066), (0.046, 0.040)], X, 24, 2.4, blue))
        foot = [(x, s * (0.478 - 0.030 * (x / 0.23) ** 2), 0.190 + 0.020 * (x / 0.23) ** 2) for x in [-0.232 + 0.464 * k / 14 for k in range(15)]]; body.append(oval("foot", foot, [((0.075 + 0.085 * (1 - abs(k - 7) / 7) ** 0.45), 0.034) for k in range(15)], (0, 1, 0), 20, 2.6, blue))
        for q in (-1, 1):
            loop = spline([(q * 0.030, s * 0.452, 0.845), (q * 0.100, s * 0.440, 0.868), (q * 0.170, s * 0.432, 0.878), (q * 0.212, s * 0.430, 0.858), (q * 0.216, s * 0.432, 0.800), (q * 0.178, s * 0.440, 0.735), (q * 0.105, s * 0.452, 0.690), (q * 0.030, s * 0.460, 0.660)], 4); body.append(pipe("grip", loop, [0.0175 + 0.004 * abs(k / (len(loop) - 1) * 2 - 1) ** 2 for k in range(len(loop))], blue, 12, role="dynamic"))
            body.append(oval("lug", [(q * half, s * 0.430, z) for z in (0.845, 0.880, 0.905, 0.918)], [(0.030, 0.030), (0.034, 0.030), (0.028, 0.024), (0.014, 0.012)], X, 12, 2.2, blue))
    o = melt("glider-body", body, 0.0075, blue, 8500, 5); o.location = (xm, 0, 0); apply_transform(o); parts = [o]; top = Z1 + 0.030
    for q in (-1, 1):
        for s in (-1, 1):
            x = xm + q * half; a = Vector((x, s * arm, top - 0.038)); b = Vector((x, s * 0.430, 0.893)); d = (b - a).normalized(); c = a + d * 0.21; parts += [chain("c", a, c, STEEL, first=X), carabiner(x, 0, h=0.05)]; shift(parts[-1], (0, 0, 0), Matrix.Translation(c - d * 0.003) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Translation((-x, 0, 0)))
            e = c + d * 0.048; parts.append(pipe("rope", [e, e.lerp(b, 0.5), b + d * -0.012], 0.0050, "rope-jute", 7, role="dynamic"))
            for p in (e + d * 0.020, b - d * 0.030): parts.append(shift(lathe("clip", [(0.003, -0.020), (0.0095, -0.019), (0.0105, -0.016), (0.0105, 0.016), (0.0095, 0.019), (0.003, 0.020)], "plastic-black-matte", segments=12, role="dynamic"), p, d.to_track_quat("Z", "Y").to_matrix().to_4x4()))
    return hang(fuse("swing-glider", parts), (xm, 0, top - 0.038))


def build():
    parts = [lumber("beam", (-2.7, -B, Z0), (2.7, B, Z1), WOOD, "x", 3, 0.006)] + frame(FRAMES[0], -1, 11) + frame(FRAMES[1], 1, 31)
    for x in (-1.68, -1.47): parts.append(bolt((x, -B, 2.235), (0, -1, 0), 0.0095)); parts.append(bolt((x, B, 2.235), (0, 1, 0), 0.0095))
    xm, half, arm = -0.565, 0.216, 0.262
    for q in (-1, 1):                                           # the arms of the glider: a 2x4 across the beam, black caps, steel straps with a bolt through the beam
        x = xm + q * half; parts.append(lumber("arm", (x - 0.019, -arm - 0.045, Z1), (x + 0.019, arm + 0.045, Z1 + 0.089), WOOD, "y", 50 + q, 0.004))
        for s in (-1, 1):
            parts.append(box("cap", (x - 0.0225, s * (arm + 0.012), Z1 - 0.003), (x + 0.0225, s * (arm + 0.049), Z1 + 0.0925), "plastic-black-matte", bevel=0.003)); parts.append(prism("strap", [(s * (B + 0.0003), Z1 + 0.072), (s * (B + 0.0003), Z1 - 0.078), (s * (B + 0.0045), Z1 - 0.078), (s * (B + 0.0045), Z1 + 0.072)], x - 0.023, x + 0.023, "x", "metal-black-powder", 0.0008, 1))
            parts.append(prism("web", [(s * (B + 0.004), Z1 - 0.004), (s * (B + 0.004), Z1 - 0.070), (s * (B + 0.075), Z1 - 0.004)], x - 0.0022, x + 0.0022, "x", "metal-black-powder", 0.0006, 1)); parts.append(bolt((x - 0.0125, s * (B + 0.0045), Z1 - 0.055), (0, s, 0), 0.0065, washer=False)); parts.append(bolt((x + 0.0125, s * (B + 0.0045), Z1 - 0.055), (0, s, 0), 0.0065, washer=False))
            parts.append(pipe("eye", [Vector((x + 0.013 * math.cos(a), s * arm, Z1 - 0.014 + 0.013 * math.sin(a))) for a in (2 * math.pi * k / 12 for k in range(12))], 0.0036, STEEL, 6, closed=True))
    spots = dict(red=-2.50, sky=-2.03, p0=0.09, p1=0.53, t0=0.87, t1=1.33, b0=1.67, b1=2.07)
    for x in spots.values(): parts += hook(x)
    fuse("swing-frame", parts); fuse("swing-brackets", bracket(FRAMES[0], 1) + bracket(FRAMES[1], -1))
    ring_handle("swing-ring-red", spots["red"], "plastic-coral-red"); ring_handle("swing-ring-blue", spots["sky"], "plastic-sky-blue"); glider(xm, half, arm); plank(spots["p0"], spots["p1"]); trapeze(spots["t0"], spots["t1"]); belt(spots["b0"], spots["b1"])
