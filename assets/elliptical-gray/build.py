"""An elliptical trainer: silver tubes, black foam grips, a dish-shaped display, two foot plates on bars that run back to the crank of the round housing. The console end is the front (-Y)."""
from famkit import *


T_, K, F_, C = "metal-silver-satin", "plastic-black-satin", "rubber-black", "metal-chrome-polished"


def bend(points, r, n): return round_corners(points, r, n)


def bolt(at, toward, r=0.0075): return place(turned("bolt", [(0, 0.0045), (r * 0.55, 0.0045), (r * 0.9, 0.0028), (r, 0.0006), (r, 0)], C, segments=12, role="dynamic"), at, toward)


def oval(name, pts, w, d, mat, seg=16, **kw):
    """A tube with an oval section, w wide (x) and d deep."""
    P = [Vector(p) for p in pts]; rings = []
    for i, p in enumerate(P): t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); y = t.cross(Vector((1, 0, 0))).normalized(); rings.append([p + Vector((1, 0, 0)) * math.cos(a) * w / 2 + y * math.sin(a) * d / 2 for a in (2 * math.pi * k / seg for k in range(seg))])
    return loft(name, rings, mat, hard=False, angle=50, **kw)


def build():
    parts = []
    # feet and the beam between them
    for y, ends in ((-0.575, True), (0.590, False)):
        parts.append(oval("foot", [(x, y, 0.040) for x in (-0.205, 0.205)], 0.050, 0.050, T_)) if False else parts.append(place(oval("foot", [(0, 0, -0.205), (0, 0, 0.205)], 0.056, 0.048, T_), (0, y, 0.0385), (1, 0, 0)))
        for s in (-1, 1):
            parts.append(place(turned("cap", [(0, 0), (0.0305, 0), (0.0318, 0.002), (0.0318, 0.030), (0.0295, 0.0345), (0, 0.0355)], F_, segments=20), (s * 0.2030, y, 0.0385), (s, 0, 0)))
            if ends:
                w = turned("wheel", [(0, -0.009), (0.0150, -0.009), (0.0165, -0.007), (0.0165, 0.007), (0.0150, 0.009), (0, 0.009)], F_, segments=18, role="dynamic"); parts.append(place(w, (s * 0.165, y - 0.026, 0.0190), (1, 0, 0))); parts += [box("fork", (s * 0.165 + q * 0.0125 - 0.0012, y - 0.040, 0.010), (s * 0.165 + q * 0.0125 + 0.0012, y + 0.004, 0.036), K, bevel=0.0008) for q in (-1, 1)]
            else: parts.append(shift(turned("pad", [(0, 0), (0.017, 0), (0.018, 0.002), (0.018, 0.012), (0, 0.013)], F_, segments=16), (s * 0.150, y, 0)))
    parts.append(bar("beam", [(0, -0.570, 0.078), (0, 0.590, 0.078)], 0.040, 0.050, T_, r=0.005, ease=0)); parts += [box("bracket", (-0.028, y - 0.026, 0.050), (0.028, y + 0.026, 0.068), T_, bevel=0.003) for y in (-0.575, 0.590)]
    # the mast
    mast = smooth_line([(0, -0.478, 0.070), (0, -0.476, 0.240), (0, -0.486, 0.480), (0, -0.506, 0.740), (0, -0.528, 1.000), (0, -0.534, 1.060)], 16); parts.append(oval("mast", mast, 0.052, 0.062, T_, 20)); parts.append(oval("socket", [(0, -0.4775, 0.060), (0, -0.477, 0.150), (0, -0.477, 0.210)], 0.060, 0.071, T_, 20))
    for z in (0.105, 0.180): parts.append(bolt((0, -0.5125, z), (0, -1, 0.0), 0.008)); parts.append(bolt((0.030, -0.478, z), (1, 0, 0)))
    # housing: a rounded shell with a seam, dark discs, and the cranks
    cy, cz, R = 0.330, 0.330, 0.226
    out = []
    for k in range(48):
        q = 2 * math.pi * k / 48; r = R * (1 + 0.10 * max(0.0, math.cos(q - math.radians(80))) ** 3 + 0.12 * max(0.0, math.cos(q - math.radians(250))) ** 4); out.append((r * math.cos(q), r * math.sin(q)))
    for s in (-1, 1):
        prof = [(0.0, 0.0008), (0.0, 0.026), (0.004, 0.036), (0.014, 0.0440), (0.030, 0.0490), (0.050, 0.0505)]; rings = [[(s * h, cy + a * (1 - i / R), cz + b * (1 - i / R)) for a, b in out] for i, h in prof]; o = loft("housing", rings, T_, hard=False, angle=45, caps=True); world_uv(o); parts.append(o)
        disc = turned("disc", [(0, 0), (0.176, 0), (0.1780, 0.0015), (0.1780, 0.0070), (0.1755, 0.0090), (0.1480, 0.0100), (0.1400, 0.0080), (0.0450, 0.0080), (0.0400, 0.0110), (0, 0.0112)], K, segments=44, role="shell"); parts.append(place(disc, (s * 0.0500, cy, cz), (s, 0, 0)))
    parts.append(loft("seam", [[(x, cy + a * 0.9965, cz + b * 0.9965) for a, b in out] for x in (-0.0009, 0.0009)], "plastic-graphite", hard=False, caps=False)); parts += [bar("stay", [(0, cy - 0.06, 0.095), (0, cy + 0.02, 0.150)], 0.040, 0.060, K, r=0.004, ease=0)]
    crank = math.radians(24); pin = 0.128
    for s in (-1, 1):
        px, py = cy + s * pin * math.cos(crank), cz + s * pin * math.sin(crank); parts.append(bar("crank", [(s * 0.0665, cy - s * 0.022 * math.cos(crank), cz - s * 0.022 * math.sin(crank)), (s * 0.0665, px + s * 0.018 * math.cos(crank), py + s * 0.018 * math.sin(crank))], 0.034, 0.011, T_, across=(0, -math.sin(crank), math.cos(crank)), r=0.004)); parts.append(rod("axle", [(s * 0.060, px, py), (s * 0.176, px, py)], 0.0085, C, segments=12)); parts.append(bolt((s * 0.0720, cy, cz), (s, 0, 0), 0.012))
        # the bar with the foot plate: from the moving arm back to the crank
        X = s * 0.158; f = Vector((X, -0.480 - s * 0.022, 0.165)); b = Vector((X, px + 0.012, py)); d = (b - f).normalized(); up = Vector((1, 0, 0)).cross(d) * 1.0; up = up if up.z > 0 else -up
        parts.append(bar("track", [f - d * 0.01, b + d * 0.012], 0.026, 0.040, T_, across=(1, 0, 0), r=0.004)); parts.append(place(turned("bearing", [(0, -0.019), (0.0215, -0.019), (0.0225, -0.017), (0.0225, 0.017), (0.0215, 0.019), (0, 0.019)], K, segments=20), b, (1, 0, 0))); parts.append(bolt(b + Vector((s * 0.019, 0, 0)), (s, 0, 0), 0.010))
        c = f.lerp(b, 0.545) + up * 0.0215; plate = []; L, H = 0.186, 0.068
        out2 = []
        for k in range(36): q = 2 * math.pi * k / 36; out2.append((H * math.copysign(abs(math.cos(q)) ** 0.45, math.cos(q)) * (1 - 0.10 * math.sin(q)), L * math.copysign(abs(math.sin(q)) ** 0.55, math.sin(q))))
        lip = lambda v: 0.018 + 0.030 * max(0.0, -v / L) ** 1.6; place3 = lambda u, v, h: c + Vector((1, 0, 0)) * u + d * v + up * h; sc = lambda u, v, k: (u * (1 - k / H), v * (1 - k / L))
        rings = [[place3(*sc(u, v, 0.006), 0.0) for u, v in out2], [place3(u, v, 0.004) for u, v in out2], [place3(u, v, lip(v) - 0.002) for u, v in out2], [place3(*sc(u, v, 0.0025), lip(v)) for u, v in out2], [place3(*sc(u, v, 0.005), lip(v) - 0.002) for u, v in out2], [place3(*sc(u, v, 0.007), 0.010) for u, v in out2], [place3(*sc(u, v, 0.011), 0.0075) for u, v in out2]]
        parts.append(loft("foot-plate", rings, F_, hard=False, angle=40))
        for j in range(9): v = -0.130 + j * 0.0325; parts.append(bar("rib", [place3(-0.048, v, 0.0082), place3(0.048, v, 0.0082)], 0.006, 0.0030, F_, across=d, r=0.0012, corner=1, ease=0.0005))
        # joint, lower arm, pivot, upper arm with its grip
        ax = s * 0.196; parts.append(bar("joint", [(X + s * 0.010, f.y, f.z), (ax + s * 0.020, f.y, f.z)], 0.040, 0.044, K, across=(0, 1, 0), r=0.006, ease=0.003)); parts.append(bolt((ax + s * 0.020, f.y, f.z), (s, 0, 0), 0.009))
        P0 = Vector((ax, -0.520, 0.925)); low = smooth_line([(ax, f.y, f.z), (ax, f.y - 0.004, 0.300), (ax, (f.y * 0.55 - 0.520 * 0.45) - 0.010, 0.560), (ax, -0.520, 0.800), (ax, -0.522, 0.925), (ax, -0.523, 1.010)], 14); parts.append(rod("lower-arm", low, 0.0165, T_, segments=14))
        arm = bend([(ax, -0.523, 0.985), (ax + s * 0.001, -0.524, 1.085), (ax + s * 0.012, -0.415, 1.205), (ax + s * 0.018, -0.392, 1.375), (ax + s * 0.018, -0.470, 1.532)], 0.085, 6); parts.append(rod("upper-arm", arm, 0.0145, T_, segments=14)); seen = 0; cut_ = []
        total = [0.0]; [total.append(total[-1] + (q - p).length) for p, q in zip(arm, arm[1:])]; start = total[-1] * 0.335
        for p, t0, q, t1 in zip(arm, total, arm[1:], total[1:]):
            if t0 < start < t1: cut_.append(p.lerp(q, (start - t0) / (t1 - t0)))
            if t1 >= start: cut_.append(q)
        L2 = [cut_[0]] + [cut_[0].lerp(cut_[1], 0.12)] + cut_[1:]; parts.append(rod("grip", L2, [0.0172] + [0.0192] * (len(L2) - 1), F_, segments=16)); e = (cut_[-1] - cut_[-2]).normalized(); parts.append(place(turned("knob", [(0.0185, -0.006), (0.0215, -0.003), (0.0250, 0.002), (0.0262, 0.008), (0.0245, 0.0135), (0.0185, 0.0170), (0.0090, 0.0185), (0, 0.0188)], K, segments=22), cut_[-1], e))
        for z in (1.000, 1.035): parts.append(bolt((ax, -0.523 - 0.0155, z), (0, -1, 0), 0.0065)); parts.append(bolt((ax + s * 0.0155, -0.523, z), (s, 0, 0), 0.0065))
        parts.append(place(turned("hub", [(0, -0.022), (0.0225, -0.022), (0.0235, -0.020), (0.0235, 0.020), (0.0225, 0.022), (0, 0.022)], T_, segments=22), P0, (1, 0, 0))); parts.append(place(turned("hub-cap", [(0.0235, 0), (0.0245, 0.002), (0.0235, 0.012), (0.0190, 0.0155), (0, 0.0165)], K, segments=22), P0 + Vector((s * 0.022, 0, 0)), (s, 0, 0)))
        parts.append(place(turned("sleeve", [(0.0165, 0), (0.0205, 0.001), (0.0205, 0.086), (0.0165, 0.087)], T_, segments=20), (s * 0.088, -0.520, 0.925), (s, 0, 0)))
        # the fixed handles, mirrored
        h = bend([(s * 0.012, -0.545, 1.070), (s * 0.066, -0.520, 1.066), (s * 0.140, -0.430, 1.085), (s * 0.146, -0.380, 1.190), (s * 0.112, -0.545, 1.315)], 0.075, 6); parts.append(rod("handle", h[:6], 0.0128, T_, segments=14)); g = h[4:]; parts.append(rod("handle-grip", [g[0]] + [g[0].lerp(g[1], 0.2)] + g[1:], [0.0150] + [0.0172] * len(g), F_, segments=16)); e = (g[-1] - g[-2]).normalized(); parts.append(place(turned("end", [(0.0172, -0.001), (0.0170, 0.004), (0.0135, 0.0095), (0.0070, 0.0120), (0, 0.0126)], F_, segments=16), g[-1], e))
    parts.append(rod("crossbar", [(-0.176, -0.520, 0.925), (0.176, -0.520, 0.925)], 0.0165, "plastic-graphite", segments=18)); parts.append(box("yoke", (-0.034, -0.546, 0.898), (0.034, -0.494, 0.952), T_, bevel=0.007))
    # clamp, tension knob, display
    parts += [box("clamp", (-0.030, -0.572, 1.046), (0.030, -0.512, 1.096), T_, bevel=0.008), box("collar", (-0.034, -0.566, 0.972), (0.034, -0.488, 1.016), K, bevel=0.007)] + [bolt((x, -0.5715, z), (0, -1, 0), 0.0075) for x, z in ((-0.017, 1.058), (0.017, 1.058), (-0.017, 1.084), (0.017, 1.084))]
    parts.append(place(turned("tension", [(0, 0), (0.0190, 0), (0.0205, 0.002)] + [(0.0205, 0.020), (0.0185, 0.0235), (0, 0.0245)], K, segments=14, angle=20), (0, -0.566, 0.994), (0, -1, 0.1)))
    n = Vector((0, 0.40, 1)).normalized(); at = Vector((0, -0.545, 1.095)); dish = turned("display", [(0, 0), (0.0270, 0), (0.0300, 0.006), (0.0380, 0.030), (0.0560, 0.066), (0.0800, 0.086), (0.0905, 0.0915), (0.0935, 0.0950), (0.0935, 0.0990), (0.0910, 0.1015), (0.0850, 0.1020), (0.0835, 0.1005), (0, 0.1005)], K, segments=48); parts.append(place(dish, at, n)); rim = turned("rim", [(0.0852, 0.1020), (0.0862, 0.1032), (0.0905, 0.1028), (0.0928, 0.1005), (0.0942, 0.0975), (0.0936, 0.0968)], T_, segments=48); parts.append(place(rim, at, n))
    face = at + n * 0.1008; R3 = n.to_track_quat("Z", "Y").to_matrix().to_4x4(); lcd = box("lcd", (-0.040, 0.004, -0.0005), (0.040, 0.046, 0.0008), "screen-lcd-gray", bevel=0.0004, role="dynamic"); flip = Matrix.Rotation(math.pi, 4, "Z"); small = [lcd] + [shift(turned("key", [(0, 0), (0.0085, 0), (0.0090, 0.0006), (0.0080, 0.0022), (0, 0.0026)], "plastic-silver-gray", segments=16, role="dynamic"), (x, -0.030, 0)) for x in (-0.034, 0, 0.034)]
    for o in small: o.data.transform(Matrix.Translation(face) @ R3 @ flip); parts.append(o)
    fuse("elliptical", parts)
