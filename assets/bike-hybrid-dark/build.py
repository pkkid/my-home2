"""A dark olive hybrid bicycle with a short suspension fork, disc brakes, flat bar, chain, and cables, hanging nose down on a wall mount.
Built upright around the middle between the hubs, front toward -X, chain on the wall side, then tilted and hung up.
Finished: wall at y = 0.30, lowest point of the front tire at z = 0."""
from garagekit import *

PAINT, BLK, RUB, CHR, SAT = "paint-bike-olive", "metal-black-powder", "rubber-black", "metal-chrome-brushed", "plastic-black-satin"
R, TR, WB, TILT = 0.331, 0.0205, 1.076, 20.1
FH, RH, BB = V((-WB / 2, 0, 0)), V((WB / 2, 0, 0)), V((0.100, 0, -0.066))
UP, BACK = V((0.3256, 0, 0.9455)), V((0.9455, 0, -0.3256))        # along the steering axis, and square to it
HB, HT, SC = FH + BACK * 0.045 + UP * 0.462, FH + BACK * 0.045 + UP * 0.600, V((0.231, 0, 0.376))
SEAT = (SC - BB).normalized()
D = dict(role="dynamic")


def torus(c, profile, mat, n, uv=None, closed=True, angle=60):
    """profile: (radius, y) around the axle; uv: across coordinate per point, along runs with the rim."""
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); L = [[bm.verts.new((c.x + r * math.cos(a), c.y + y, c.z + r * math.sin(a))) for r, y in profile] for a in (2 * math.pi * i / n for i in range(n))]; m = len(profile); size = material_spec(mat).get("size_m", [1, 1]); rep = round(2 * math.pi * profile[m // 2][0] / size[0]) or 1; acc = [0]
    for k in range(m): acc.append(acc[-1] + math.dist(profile[k], profile[(k + 1) % m]))
    for i in range(n):
        for k in range(m if closed else m - 1):
            j, q = (i + 1) % n, (k + 1) % m; f = bm.faces.new((L[i][k], L[i][q], L[j][q], L[j][k])); vv = (uv[k], uv[q] if q else uv[0]) if uv else (acc[k] / size[1], acc[k + 1] / size[1])
            for l, (a, b) in zip(f.loops, ((i, 0), (i, 1), (i + 1, 1), (i + 1, 0))): l[lay].uv = (a / n * rep, vv[b])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); o = add("t", me, mat, **D); smooth(o, angle); return o


def toothed(c, y, r, teeth, depth, mat, hole=0.0, t=0.0022, spokes=0):
    out = [(c.x + q * math.cos(a), c.z + q * math.sin(a)) for k in range(teeth) for q, a in ((r - depth, (k - 0.30) * 2 * math.pi / teeth), (r, (k - 0.10) * 2 * math.pi / teeth), (r, (k + 0.10) * 2 * math.pi / teeth), (r - depth, (k + 0.30) * 2 * math.pi / teeth))]; holes = [circle(c.x, c.z, hole, 24)[::-1]] if hole else []
    if spokes: holes = [[(c.x + q * math.cos(a), c.z + q * math.sin(a)) for q, a in [(hole, u - 0.30), (hole, u + 0.30)] + [(r - depth * 2.4, u + 0.36 - 0.18 * i) for i in range(5)]][::-1] for u in (2 * math.pi * k / spokes for k in range(spokes))]
    return plate(out, t, mat, 0, "xz", c.y + y - t / 2, holes=holes, **D)


def wheel(c, rear):
    n = 56; tire = [(R + TR * math.cos(a), TR * math.sin(a)) for a in (math.radians(-160 + 40 * k) for k in range(9))]; uv = [0.5 + max(-0.036, min(0.036, math.radians(-160 + 40 * k) * TR)) / 0.0756 for k in range(9)]
    p = [torus(c, tire, "rubber-tire-tread", n, uv, closed=False), torus(c, [(0.3155, -0.0125), (0.3155, 0.0125), (0.3060, 0.0122), (0.2935, 0.0085), (0.2905, 0.0), (0.2935, -0.0085), (0.3060, -0.0122)], "enamel-black-cabinet", n, angle=30)]
    fl = (0.033, 0.030) if not rear else (0.034, 0.018); hr = 0.021 if not rear else 0.0225
    p.append(turned([(0, -0.052), (0.0095, -0.052), (0.0095, -fl[0] - 0.006), (hr + 0.004, -fl[0] - 0.0015), (hr + 0.004, -fl[0] + 0.0015), (0.0135, -fl[0] + 0.007), (0.0135, fl[1] - 0.007), (hr + 0.004, fl[1] - 0.0015), (hr + 0.004, fl[1] + 0.0015), (0.0095, fl[1] + 0.006), (0.0095, 0.052), (0, 0.052)], c, (0, 1, 0), "enamel-black-cabinet", 24, **D))
    for k in range(32):                                    # laced over three
        side = -1 if k % 2 else 1; a = 2 * math.pi * k / 32; turn = 1 if (k // 2) % 2 else -1; b = a - turn * math.radians(66); y = side * fl[0 if side < 0 else 1] + side * 0.0012 * turn; A = c + V((hr * math.cos(b), y, hr * math.sin(b))); B = c + V((0.2915 * math.cos(a), side * 0.0025, 0.2915 * math.sin(a))); d = (B - A).normalized()
        p += [pipe([A, B], 0.00095, "metal-black-powder", bend=0, segments=4, caps=False, **D), pipe([B - d * 0.013, B + d * 0.002], 0.0019, "metal-silver-satin", bend=0, segments=5, caps=False, **D)]
    a = math.radians(-70 if rear else 200); p.append(pipe([c + V((0.291 * math.cos(a), 0, 0.291 * math.sin(a))), c + V((0.252 * math.cos(a), 0, 0.252 * math.sin(a)))], 0.0029, SAT, bend=0, segments=8, **D))
    disc = lambda q, m: [(c.x + (q + (0.0022 if k % 2 else -0.0022)) * math.cos(2 * math.pi * k / m), c.z + (q + (0.0022 if k % 2 else -0.0022)) * math.sin(2 * math.pi * k / m)) for k in range(m)]
    holes = [[(c.x + q * math.cos(u + s), c.z + q * math.sin(u + s)) for q, s in ((0.030, 0.10), (0.030, 0.78), (0.058, 0.98), (0.0600, 0.62), (0.058, 0.26))][::-1] for u in (2 * math.pi * k / 6 for k in range(6))] + [circle(c.x + 0.071 * math.cos(u), c.z + 0.071 * math.sin(u), 0.0034, 6)[::-1] for u in (2 * math.pi * (k + 0.5) / 18 for k in range(18))]
    p.append(plate(disc(0.0795, 48), 0.0018, "metal-chrome-brushed", 0, "xz", c.y - 0.0445, holes=holes, **D)); p.append(turned([(0.030, 0), (0.030, 0.003), (0, 0.003)], c + V((0, -0.0440, 0)), (0, -1, 0), BLK, 20, **D)); return p


def tube_(a, b, r, r2=None, seg=18, mat=PAINT, squash=None): return pipe([V(a), V(b)], [r, r2 or r], mat, bend=0, segments=seg, squash=squash, **D)


def frame():
    head = lambda s: HB + (HT - HB) * s; j = V((0, 0, 0)); p = [turned([(0.0205, 0), (0.0245, 0.001), (0.0250, 0.012), (0.0225, 0.030), (0.0225, (HT - HB).length - 0.030), (0.0245, (HT - HB).length - 0.010), (0.0240, (HT - HB).length - 0.001), (0.0205, (HT - HB).length)], HB, UP, PAINT, 28, **D)]
    p += [tube_(head(0.80), SC - SEAT * 0.012, 0.0190, 0.0155), tube_(head(0.26), BB + V((-0.010, 0, 0.012)), 0.0245, 0.0225, 26), tube_(BB, SC + SEAT * 0.026, 0.0168, 0.0165)]
    p.append(turned([(0, -0.043), (0.0150, -0.043), (0.0160, -0.0415), (0.0195, -0.0410), (0.0205, -0.0360), (0.0215, -0.035), (0.0215, 0.035), (0.0205, 0.036), (0, 0.036)], BB, (0, 1, 0), PAINT, 26, **D)); p.append(turned([(0.0190, 0), (0.0190, 0.014), (0.0165, 0.0145)], SC + SEAT * 0.014, SEAT, BLK, 24, **D)); p.append(box("b", SC + SEAT * 0.020 + V((0.017, -0.010, -0.007)), SC + SEAT * 0.020 + V((0.029, 0.010, 0.007)), BLK, bevel=0.002, **D))
    for s in (-1, 1):
        d = RH + V((-0.004, s * 0.064, 0.004)); p += [pipe([BB + V((0.016, s * 0.018, 0.004)), BB + V((0.075, s * 0.030, 0.008)), RH + V((-0.075, s * 0.057, -0.006)), d], 0.0098, PAINT, bend=0.05, segments=14, **D), pipe([SC - SEAT * 0.050 + V((0.002, s * 0.009, 0)), SC + V((0.048, s * 0.030, -0.086)), RH + V((-0.055, s * 0.055, 0.072)), d], 0.0076, PAINT, bend=0.05, segments=14, **D)]
        p.append(plate([(d.x - 0.020, d.z - 0.012), (d.x + 0.004, d.z - 0.020), (d.x + 0.018, d.z - 0.010), (d.x + 0.018, d.z + 0.010), (d.x + 0.002, d.z + 0.022), (d.x - 0.018, d.z + 0.012)], 0.006, PAINT, 0.0012, "xz", d.y - 0.003, **D))
    # fork: black lowers, bright stanchions, crown, brace over the tire
    low = FH + BACK * 0.0; axis = UP
    for s in (-1, 1):
        a = FH + V((0, s * 0.054, 0)) - UP * 0.012 + BACK * 0.020; p.append(pipe([a, a + UP * 0.100, a + UP * 0.300], [0.0145, 0.0165, 0.0185], BLK, segments=20, **D)); p.append(turned([(0.0205, 0), (0.0205, 0.010), (0.0150, 0.013)], a + UP * 0.297, UP, RUB, 20, **D)); p.append(tube_(a + UP * 0.300, a + UP * 0.415, 0.0138, mat="metal-chrome-polished", seg=20)); p.append(turned([(0.0150, 0), (0.0172, 0.002), (0.0172, 0.030), (0.0150, 0.034), (0, 0.035)], a + UP * 0.413, UP, BLK, 20, **D)); p.append(turned([(0.011, -0.003), (0.015, 0), (0.015, 0.016), (0.011, 0.019), (0, 0.019)], FH + V((0, s * 0.056, 0)), (0, s, 0), BLK, 16, **D))
    q = FH + BACK * 0.020 + UP * 0.352; p.append(pipe([FH + BACK * 0.004 + UP * 0.270 + V((0, -0.054, 0)), q + V((0, -0.047, 0.014)) - BACK * 0.012, q + V((0, 0, 0.026)) - BACK * 0.014, q + V((0, 0.047, 0.014)) - BACK * 0.012, FH + BACK * 0.004 + UP * 0.270 + V((0, 0.054, 0))], 0.0085, BLK, bend=0.03, segments=12, **D))
    o = plate(soften([(-0.012, -0.071), (0.010, -0.071), (0.034, -0.040), (0.048, -0.021), (0.048, 0.021), (0.034, 0.040), (0.010, 0.071), (-0.012, 0.071), (-0.018, 0.060), (-0.012, 0.030), (0.002, 0), (-0.012, -0.030), (-0.018, -0.060)], 0.011, 4), 0.026, BLK, 0.007, "xy", 0, segments=3, angle=60, **D); m = Matrix((BACK, V((0, 1, 0)), UP)).transposed().to_4x4(); m.translation = FH + BACK * 0.020 + UP * 0.409; o.data.transform(m); o.data.update(); p.append(o)
    p.append(turned([(0.0200, 0), (0.0235, 0.0015), (0.0240, 0.010), (0.0235, 0.030)], HB - UP * 0.029, UP, BLK, 24, **D))
    return p


def cockpit():
    top = HT + UP * 0.034; p = [turned([(0.0230, 0), (0.0230, 0.008), (0.0165, 0.010), (0.0165, 0.034)], HT, UP, BLK, 24, **D)]; st = top + UP * 0.018; clamp = st + V((-0.088, 0, 0.032))
    p += [turned([(0.0195, 0), (0.0200, 0.001), (0.0200, 0.036), (0.0170, 0.039), (0, 0.040)], top, UP, BLK, 24, **D), tube_(st, clamp, 0.0165, 0.0175, 20, BLK), turned([(0.0205, -0.022), (0.0215, -0.020), (0.0215, 0.020), (0.0205, 0.022)], clamp, (0, 1, 0), BLK, 24, **D)]
    bar = lambda y: clamp + V((0.040 * (abs(y) / 0.290) ** 1.4, y, 0.018 * min(1, abs(y) / 0.12))); ys = [-0.290 + 0.580 * k / 16 for k in range(17)]; p.append(pipe([bar(y) for y in ys], [0.0111 + 0.0045 * max(0, 1 - abs(y) / 0.09) ** 0.6 for y in ys], BLK, segments=16, **D)); lines = []
    for s in (-1, 1):
        a, b = bar(s * 0.2905), bar(s * 0.165); L = (b - a).length; pr = [(0, 0), (0.0165, 0.0005), (0.0178, 0.003), (0.0178, 0.007), (0.0160, 0.009)]
        for k in range(8): z = 0.012 + k * 0.0134; pr += [(0.0162, z), (0.0162, z + 0.0094), (0.0150, z + 0.0114)]
        pr += [(0.0170, 0.120), (0.0170, L - 0.001), (0.0113, L)]; p.append(turned(pr, a, b - a, RUB, 14, 30, **D)); m = bar(s * 0.142); f = V((-1, 0, -0.62)).normalized()
        p.append(turned([(0.0152, -0.010), (0.0160, -0.008), (0.0160, 0.008), (0.0152, 0.010)], m, (0, 1, 0), BLK, 18, **D)); p.append(pipe([m + f * 0.008, m + f * 0.030, m + f * 0.036 + V((0, s * 0.028, 0))], 0.0072, BLK, bend=0.012, segments=10, squash=(1, 1.2), **D))
        lev = [m + f * 0.034 + V((0, s * 0.010, 0)), m + f * 0.047 + V((0, s * 0.040, -0.002)), m + f * 0.050 + V((0, s * 0.085, 0)), m + f * 0.054 + V((0, s * 0.125, 0.002))]; p.append(pipe(lev, [0.0060, 0.0062, 0.0056, 0.0046], BLK, segments=10, squash=(1.25, 0.62), **D)); p.append(turned([(0, 0), (0.0058, 0.001), (0.0064, 0.006), (0.0040, 0.0105), (0, 0.0115)], lev[-1] - V((0, s * 0.004, 0)), (0, s, 0), BLK, 10, **D))
        g = bar(s * 0.118); p += [box("shift", g + V((-0.026, -0.015, -0.034)), g + V((0.014, 0.015, -0.010)), SAT, bevel=0.006, **D), box("thumb", g + V((-0.004, s * 0.006, -0.040)) , g + V((0.026, s * 0.024, -0.034)), SAT, bevel=0.0025, **D), box("win", g + V((-0.020, -0.011, -0.0105)), g + V((0.006, 0.011, 0.013)), SAT, bevel=0.005, **D)]; lines.append((m + f * 0.026 - V((0, s * 0.010, 0)), g + V((-0.026, 0, -0.020))))
    # cables: loops in front of the head tube, then along the down tube
    dt = lambda t, side, off=0.027: HB + (HT - HB) * 0.26 + (BB + V((-0.010, 0, 0.012)) - HB - (HT - HB) * 0.26) * t + V((0.0, side, 0)) + V((-0.55, 0, -0.83)) * off * 0.86; C = SAT
    (bl, sl), (br, sr) = lines; hose = lambda pts, r=0.0024: p.append(tube("c", [V(q) for q in pts], [r] * len(pts), C, segments=5, **D)); F = FH + V((0, -0.054, 0))
    hose([bl, bl + V((-0.055, 0.03, -0.01)), HB + V((-0.085, -0.035, 0.05)), F + UP * 0.300 + V((-0.024, -0.010, 0)), F + UP * 0.120 + V((-0.004, -0.021, 0)), F + UP * 0.092 + BACK * 0.030 + V((0, -0.006, 0))])
    hose([br, br + V((-0.060, -0.04, -0.01)), HB + V((-0.075, 0.020, 0.06)), HB + V((-0.030, -0.020, -0.028)), dt(0.10, -0.008), dt(0.50, -0.008), dt(0.93, -0.010), BB + V((0.030, -0.034, -0.016)), RH + V((-0.16, -0.050, -0.018)), RH + V((-0.070, -0.066, 0.012))])
    hose([sr, sr + V((-0.055, -0.03, 0)), HB + V((-0.062, 0.022, 0.075)), HB + V((-0.026, 0.010, -0.026)), dt(0.10, 0.004), dt(0.50, 0.004), dt(0.93, 0.004), BB + V((0.030, 0.026, -0.022)), RH + V((-0.10, 0.066, -0.020)), RH + V((0.045, 0.082, 0.0)), RH + V((0.034, 0.082, -0.035))], 0.0021)
    return p


def seat():
    a = SC + SEAT * 0.020; b = SC + SEAT * 0.170; p = [tube_(a, b, 0.0136, mat=BLK, seg=20), turned([(0, -0.019), (0.0170, -0.019), (0.0185, -0.015), (0.0185, 0.015), (0.0170, 0.019), (0, 0.019)], b + V((0, 0, 0.004)), (0, 1, 0), BLK, 18, **D)]; o = b + V((0, 0, 0.022))
    for s in (-1, 1): p.append(pipe([o + V((-0.105, s * 0.010, 0.022)), o + V((-0.045, s * 0.021, -0.004)), o + V((0.040, s * 0.022, -0.004)), o + V((0.098, s * 0.040, 0.030))], 0.0035, "metal-silver-satin", bend=0.03, segments=8, **D))
    # saddle: x from the nose to the tail, half width, height of the top, drop of the sides
    S = [(-0.150, 0.006, 0.034, 0.010), (-0.147, 0.013, 0.039, 0.018), (-0.135, 0.0185, 0.0425, 0.025), (-0.100, 0.0215, 0.0435, 0.030), (-0.050, 0.0260, 0.0425, 0.032), (-0.005, 0.0370, 0.0420, 0.032), (0.035, 0.0545, 0.0435, 0.030), (0.070, 0.0700, 0.0470, 0.028), (0.100, 0.0745, 0.0500, 0.026), (0.118, 0.0680, 0.0510, 0.022), (0.128, 0.0500, 0.0490, 0.015), (0.131, 0.0300, 0.0455, 0.008)]; n = 18; secs = []
    for x, w, z, d in S:
        row = []
        for k in range(n):
            t = 2 * math.pi * k / n; c, s = math.cos(t), math.sin(t); y = w * math.copysign(abs(c) ** 0.75, c); dip = 0.0030 * math.exp(-(y / 0.010) ** 2) * (1 if -0.09 < x < 0.11 else 0); zz = z - (0.42 * d) * (abs(y) / w) ** 2.4 - dip if s >= 0 else z - 0.42 * d - 0.58 * d * min(1.0, 1.7 * abs(s) ** 0.8); row.append(o + V((x + 0.012, y, zz)))
        secs.append(row)
    sad = loft(secs, "vinyl-black", 70, sharp=False, **D); p.append(smoother(sad, 1, 75)); return p


def drive():
    y = 0.046; p = [toothed(BB, y, 0.0885, 42, 0.0042, BLK, 0.040, 0.0030, spokes=5), toothed(BB, y - 0.008, 0.0640, 30, 0.0040, BLK, 0.030, 0.0024)]
    for k in range(6): p.append(toothed(RH, 0.022 + k * 0.0062, 0.0605 - k * 0.0066, 30 - k * 3, 0.0036, "metal-silver-satin", 0, 0.0018))
    p.append(turned([(0, -0.062), (0.0125, -0.062), (0.0135, -0.058), (0.0135, 0.064), (0.0125, 0.068), (0, 0.068)], BB, (0, 1, 0), BLK, 20, **D))
    for s in (-1, 1):                                      # cranks and pedals
        d = V((math.cos(math.radians(-28)), 0, math.sin(math.radians(-28)))) * -s; a = BB + V((0, s * 0.062, 0)); b = a + d * 0.170 + V((0, s * 0.010, 0)); p.append(pipe([a - d * 0.010, a + d * 0.040, a + d * 0.120 + V((0, s * 0.006, 0)), b + d * 0.006], [0.0150, 0.0135, 0.0110, 0.0125], BLK, segments=14, squash=(0.62, 1.0), **D))
        p.append(turned([(0, 0), (0.0175, 0), (0.0185, 0.002), (0.0185, 0.013), (0.0165, 0.016), (0.0090, 0.017), (0.0080, 0.0145), (0, 0.0145)], a - V((0, s * 0.008, 0)), (0, s, 0), BLK, 20, **D))
        c = b + V((0, s * 0.052, 0)); p.append(rod(b, b + V((0, s * 0.092, 0)), 0.0058, CHR, 10, **D)); tilt = Matrix.Rotation(math.radians(-TILT * 0.6), 4, "Y"); bits = [box("p", (-0.046, -0.040, -0.0105), (-0.034, 0.040, 0.0105), SAT, bevel=0.003, **D), box("p", (0.034, -0.040, -0.0105), (0.046, 0.040, 0.0105), SAT, bevel=0.003, **D), box("p", (-0.036, -0.041, -0.0095), (0.036, -0.032, 0.0095), SAT, bevel=0.003, **D), box("p", (-0.036, 0.032, -0.0095), (0.036, 0.041, 0.0095), SAT, bevel=0.003, **D), box("p", (-0.013, -0.036, -0.0110), (0.013, 0.036, 0.0110), SAT, bevel=0.004, **D)]
        for q in bits: q.data.transform(tilt); q.data.transform(Matrix.Translation(c)); q.data.update()
        p += bits
    # derailleur and chain
    g = RH + V((0.012, 0.050, -0.052)); h = RH + V((-0.012, 0.050, -0.112)); cy = 0.0380; p += [toothed(V((g.x, 0, g.z)), cy, 0.0190, 11, 0.004, SAT, 0, 0.0050), toothed(V((h.x, 0, h.z)), cy, 0.0190, 11, 0.004, SAT, 0, 0.0050)]
    for yy in (cy - 0.0055, cy + 0.0040): p.append(plate([(g.x - 0.012, g.z + 0.010), (g.x + 0.012, g.z + 0.008), (h.x + 0.013, h.z - 0.006), (h.x + 0.004, h.z - 0.013), (h.x - 0.010, h.z - 0.007)][::-1], 0.0016, BLK, 0.0004, "xz", yy, **D))
    p.append(pipe([RH + V((0.004, 0.068, -0.014)), RH + V((0.026, 0.072, -0.030)), RH + V((0.020, 0.058, -0.050))], [0.0100, 0.0125, 0.0095], BLK, segments=12, **D)); r1, r2 = 0.0865, 0.0395; path = []; A = lambda c, r, yy, a0, a1, n: [V((c.x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), yy, c.z + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))) for i in range(n + 1)]
    path = A(BB, r1, y, 262, 98, 22) + A(RH, r2, cy, 88, -28, 10) + A(V((g.x, 0, g.z)), 0.0175, cy, 40, -30, 3)[::1] + A(V((h.x, 0, h.z)), 0.0175, cy, 150, 262, 6); L = []; walk = 0.0; seg = path + [path[0]]; step = 0.00635
    pos = 0.0; total = sum((b - a).length for a, b in zip(seg, seg[1:])); count = int(total / step) // 2 * 2; k = 0; acc = 0.0
    for i in range(count):
        t = total * i / count
        while acc + (seg[k + 1] - seg[k]).length < t: acc += (seg[k + 1] - seg[k]).length; k += 1
        L.append(seg[k].lerp(seg[k + 1], (t - acc) / max((seg[k + 1] - seg[k]).length, 1e-9)))
    bm = bmesh.new(); rings = []                           # links: narrow and wide in turn
    for i in range(count):
        t = (L[(i + 1) % count] - L[i - 1]).normalized(); n = V((-t.z, 0, t.x)); w = 0.0040 if i % 2 else 0.0026; hh = 0.0042 if i % 2 else 0.0031; rings.append([bm.verts.new(L[i] + V((0, a * w, 0)) + n * b * hh) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("chain"); bm.to_mesh(me); bm.free(); o = add("chain", me, "metal-silver-satin", **D); smooth(o, 20); p.append(o)
    # brake calipers and the kickstand
    for c, dx, dz in ((FH, 0.066, 0.044), (RH, -0.060, 0.050)): q = c + V((dx, -0.0445, dz)); p += [box("cal", q + V((-0.018, -0.0165, -0.020)), q + V((0.018, 0.0165, 0.020)), BLK, bevel=0.005, **D), turned([(0.0125, 0), (0.0125, 0.004), (0.0100, 0.006), (0, 0.006)], q + V((0, -0.0165, 0)), (0, -1, 0), SAT, 16, **D), box("arm", q + V((-0.006 if dx > 0 else -0.012, 0.004, -0.030)), q + V((0.012, 0.012, 0.024)), BLK, bevel=0.002, **D)]
    k = RH + V((-0.050, -0.070, -0.012)); p += [box("ks", k + V((-0.018, -0.010, -0.012)), k + V((0.018, 0.010, 0.012)), BLK, bevel=0.004, **D), pipe([k + V((0, -0.004, -0.002)), k + V((0.050, -0.012, -0.004)), k + V((0.285, -0.016, 0.014))], [0.0090, 0.0085, 0.0075], BLK, segments=12, **D), turned([(0.0085, 0), (0.0105, 0.003), (0.0105, 0.024), (0.0080, 0.027), (0, 0.027)], k + V((0.270, -0.0157, 0.0128)), (0.997, -0.017, 0.076), RUB, 12, **D)]
    return p


def build():
    parts = {"wheels": wheel(FH, False) + wheel(RH, True), "frame": frame() + drive(), "cockpit": cockpit() + seat()}; objs = [fuse(k, v, "dynamic") for k, v in parts.items()]
    m = Matrix.Rotation(math.radians(-TILT), 4, "Y"); f = m @ FH; move_ = Matrix.Translation(V((0, 0, -f.z + R + TR))) @ m
    for o in objs: o.data.transform(move_); o.data.update()
    # mount: a wall plate, two arms under the top tube with rubber cradles, and a bar down to a rest
    a = move_ @ (HB + (HT - HB) * 0.80); b = move_ @ SC; wall = 0.300; p = []; at = lambda t: a.lerp(b, t); d = (b - a).normalized(); up = V((-d.z, 0, d.x)); mid = at(0.70); p.append(plate(rrect(mid.x - 0.070, mid.z - 0.085, mid.x + 0.070, mid.z + 0.030, 0.008, 4), 0.004, "metal-black-powder", 0.0012, "xz", wall - 0.004, **D))
    p += [screw((mid.x + x, wall - 0.004, mid.z + z), (0, -1, 0), 0.005, CHR) for x, z in ((-0.055, 0.015), (0.055, 0.015), (0, -0.070))]
    for t in (0.61, 0.79):
        q = at(t); r = 0.0190 + (0.0155 - 0.0190) * t; e = q - up * (r + 0.0085); p.append(pipe([(e.x, wall - 0.004, e.z - 0.006), (e.x, -0.026, e.z - 0.006), (e.x, -0.036, e.z + 0.022)], 0.0070, "metal-black-powder", bend=0.014, segments=12, **D)); p.append(pipe([(e.x, 0.030, e.z - 0.0055), (e.x, -0.027, e.z - 0.0055), (e.x, -0.0362, e.z + 0.023)], 0.0092, RUB, bend=0.014, segments=12, **D))
    fuse("mount", p, "dynamic")
