"""A portable table saw: gray slotted table, orange housing in a tube frame, aluminum fence rail with a yellow scale, folding stand with two wheels.
Front toward -Y, carrying handle at -X, wheels at +X."""
from garagekit import *

TAB, TUBE, ORA, BLK, GRA, ALU_, SIL, RUB = "metal-table-gray", "plastic-silver-gray", "plastic-orange", "plastic-black-satin", "plastic-graphite", "metal-aluminum-extruded", "metal-silver-satin", "rubber-black"
D = dict(role="dynamic")
X0, X1, Y0, Y1, TOP = -0.280, 0.445, -0.255, 0.285, 0.806
SLOTS = (-0.095, 0.150)


def table():
    """Cast top: a section with two T-slots and thin grooves, extruded front to back, and an opening for the insert."""
    t, d = 0.030, 0.0095; top = [(X0, TOP - t), (X0, TOP - 0.004), (X0 + 0.004, TOP)]; g = 0.0016
    x = X0 + 0.030; edges = sorted([(s - 0.0095, s + 0.0095, d) for s in SLOTS] + [(0.304, 0.3065, 0.006)] + [(q - g / 2, q + g / 2, 0.0010) for q in [X0 + 0.030 * k for k in range(1, 24)] if all(abs(q - s) > 0.020 for s in SLOTS) and abs(q - 0.305) > 0.012 and not 0.018 < q < 0.122])
    for a, b, q in edges: top += [(a, TOP), (a, TOP - q), (b, TOP - q), (b, TOP)]
    top += [(X1 - 0.004, TOP), (X1, TOP - 0.004), (X1, TOP - t)]; ins = (0.030, 0.112); Ya, Yb = -0.165, 0.200
    # around the insert the top is in three pieces, so that the opening is real
    L = [p for p in top if p[0] < ins[0]] + [(ins[0], TOP), (ins[0], TOP - t)]; R_ = [(ins[1], TOP - t), (ins[1], TOP)] + [p for p in top if p[0] > ins[1]]; kw = dict(angle=30); p = [plate(L, Y1 - Y0, TAB, 0, "xz", Y0, **kw), plate(R_, Y1 - Y0, TAB, 0, "xz", Y0, **kw)]
    p += [box("a", (ins[0], Y0, TOP - t), (ins[1], Ya, TOP), TAB, bevel=0), box("a", (ins[0], Yb, TOP - t), (ins[1], Y1, TOP), TAB, bevel=0)]
    m = (ins[0] + ins[1]) / 2; out = rrect(ins[0] + 0.0008, Ya + 0.0008, ins[1] - 0.0008, Yb - 0.0008, 0.010, 4); hole = rrect(m - 0.005, Ya + 0.050, m + 0.005, Yb - 0.040, 0.0049, 4)[::-1]; ring = circle(m, Yb - 0.018, 0.009, 14)[::-1]
    p.append(plate(out, 0.005, ORA, 0.0007, "xy", TOP - 0.0056, holes=[hole, ring], **D)); p.append(box("under", (ins[0], Ya, TOP - 0.026), (ins[1], Yb, TOP - 0.022), "backing-black", bevel=0, **D))
    for y in (Ya + 0.014, Yb - 0.012): p += [screw((x, y, TOP - 0.0009), (0, 0, 1), 0.0036, SIL, 10) for x in (ins[0] + 0.012, ins[1] - 0.012)]
    p.append(plate(rrect(X0 + 0.004, Y0 + 0.006, X1 - 0.004, Y1 - 0.004, 0.012, 3), 0.010, TAB, 0.002, "xy", TOP - t - 0.0085))
    return p


def rails():
    p = []; a, b = -0.420, 0.535; z = 0.764
    f = [(-0.300, z), (-0.300, z + 0.034), (-0.297, z + 0.0385), (-0.2595, z + 0.0385), (-0.2595, z + 0.030), (-0.2560, z + 0.030), (-0.2560, z), (-0.2700, z), (-0.2700, z + 0.004), (-0.2860, z + 0.004), (-0.2860, z)]
    face = [(-0.300, z + 0.010), (-0.2978, z + 0.0112), (-0.2978, z + 0.0142), (-0.300, z + 0.0154)]; f = f[:1] + face + f[1:]; p.append(lengthwise(plate(f, b - a, ALU_, 0, "yz", a, angle=30)))
    p.append(box("scale", (a + 0.002, -0.2945, z + 0.0384), (b - 0.002, -0.2765, z + 0.0391), "plastic-yellow-pale", bevel=0, **D))
    for s, x in ((-1, a), (1, b)): p.append(plate(rrect(-0.3015, z - 0.0015, -0.2545, z + 0.0400, 0.004, 3), 0.007, BLK, 0.0016, "yz", x - (0.0035 if s < 0 else 0.0035), **D))
    # sight window in the middle
    p += [box("w", (0.074, -0.3018, z + 0.0225), (0.102, -0.2740, z + 0.0425), BLK, bevel=0.0025, **D), box("w", (0.079, -0.2930, z + 0.0420), (0.097, -0.2780, z + 0.0432), "plastic-white", bevel=0.0004, **D), box("w", (0.0876, -0.2930, z + 0.0430), (0.0884, -0.2780, z + 0.0435), "plastic-red-gloss", bevel=0, **D)]
    p.append(lengthwise(plate([(0.285, z), (0.285, z + 0.032), (0.288, z + 0.036), (0.300, z + 0.036), (0.300, z)], b - a - 0.10, ALU_, 0, "yz", a + 0.05, angle=30)))
    for x in (-0.24, 0.10, 0.40): p += hexbolt((x, 0.300, z + 0.017), (0, 1, 0), 0.0052, 0.0042)
    return p


def housing():
    """The orange shell with its control panel."""
    y0, y1, z0, z1 = -0.205, 0.225, 0.542, 0.770; p = []
    shell = [(-0.158, z1), (-0.166, 0.640), (-0.168, z0 + 0.028), (-0.150, z0 + 0.004), (-0.060, z0), (0.150, z0), (0.238, z0 + 0.004), (0.256, z0 + 0.028), (0.255, 0.640), (0.250, z1)]; p.append(plate(soften(shell, 0.016, 4), y1 - y0, ORA, 0.007, "xz", y0, segments=3))
    p.append(plate(soften([(-0.150, 0.764), (-0.156, 0.575), (-0.140, 0.560), (-0.062, 0.560), (-0.052, 0.575), (-0.060, 0.764)], 0.010, 4), 0.020, ORA, 0.007, "xz", y0 - 0.014, segments=3))              # raised field of the switch
    # switch: black plate, red paddle with a hole, green button behind
    x, z = -0.108, 0.622; yy = y0 - 0.014; p.append(plate(rrect(x - 0.031, z - 0.052, x + 0.031, z + 0.054, 0.007, 4), 0.006, BLK, 0.002, "xz", yy - 0.004, **D)); p.append(box("hood", (x - 0.026, yy - 0.018, z + 0.036), (x + 0.026, yy - 0.002, z + 0.047), BLK, bevel=0.003, **D))
    p += [plate(rrect(x - 0.0225, z - 0.036, x + 0.0225, z + 0.034, 0.005, 4), 0.005, "plastic-red-gloss", 0.0018, "xz", yy - 0.0130, holes=[rrect(x - 0.011, z + 0.002, x + 0.011, z + 0.026, 0.002, 2)[::-1]], **D), box("g", (x - 0.0095, yy - 0.0100, z + 0.0035), (x + 0.0095, yy - 0.003, z + 0.0245), "plastic-green-tool", bevel=0.0015, **D), box("lip", (x - 0.0225, yy - 0.0250, z - 0.044), (x + 0.0225, yy - 0.0085, z - 0.030), "plastic-red-gloss", bevel=0.004, **D), box("s", (x - 0.024, yy - 0.0080, z - 0.030), (x + 0.024, yy - 0.0035, z + 0.032), BLK, bevel=0.001, **D)]
    # bevel slot: an arc around a point above the table, black, with a silver scale under it
    c = (0.078, 0.838); arc = lambda r, a, b, n=16: [(c[0] + r * math.sin(math.radians(a + (b - a) * i / n)), c[1] - r * math.cos(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]; band = lambda r0, r1, a, b, y, d, m, bev=0.0015, n=16: plate(arc(r0, a, b, n) + arc(r1, b, a, n), d, m, bev, "xz", y, **D)
    p += [band(0.200, 0.146, -26, 42, y0 - 0.009, 0.014, BLK, 0.004), band(0.186, 0.160, -22, 38, y0 - 0.0102, 0.004, "backing-black", 0.0005), band(0.228, 0.206, -4, 34, y0 - 0.0026, 0.004, SIL, 0.0005)]
    for k in range(10): a = 0 + 3.4 * k; p.append(band(0.226, 0.219 if k % 3 else 0.214, a - 0.16, a + 0.16, y0 - 0.0029, 0.002, "metal-black", 0, 1))
    # handwheel with its big and small knob
    h = V((0.004, y0 - 0.010, 0.632)); p.append(turned([(0, 0.004), (0.018, 0.004), (0.020, 0.016), (0.0385, 0.018), (0.0415, 0.021), (0.0425, 0.027), (0.0410, 0.033), (0.0370, 0.036), (0.0325, 0.034), (0.0300, 0.029), (0.0230, 0.027), (0, 0.027)], h, (0, -1, 0), BLK, 40, **D))
    for k in range(10): a = 2 * math.pi * k / 10; q = h + V((0.0405 * math.cos(a), -0.027, 0.0405 * math.sin(a))); p.append(turned([(0.0052, -0.0085), (0.0062, -0.006), (0.0062, 0.006), (0.0052, 0.0085)], q, (0, -1, 0), BLK, 8, **D))
    p.append(turned([(0.0200, 0.020), (0.0225, 0.024), (0.0230, 0.034), (0.0215, 0.0385), (0.0185, 0.0400), (0, 0.0405)], h, (0, -1, 0), ORA, 28, **D)); p.append(box("s", h + V((-0.013, -0.0418, -0.0018)), h + V((0.013, -0.0400, 0.0018)), "plastic-orange-red", bevel=0.0006, **D))
    q = h + V((0.036, -0.030, -0.026)); p.append(turned([(0.0075, 0), (0.0075, 0.006), (0.0125, 0.009), (0.0140, 0.016), (0.0140, 0.030), (0.0120, 0.036), (0, 0.037)], q, (0, -1, 0), ORA, 22, **D))
    # blank dark label field, latch, screws
    p.append(plate(soften([(0.066, 0.562), (0.176, 0.562), (0.178, 0.590), (0.068, 0.590)], 0.003, 2), 0.0016, GRA, 0.0005, "xz", y0 - 0.0010, **D)); p.append(plate(soften([(-0.050, 0.562), (0.060, 0.562), (0.060, 0.590), (0.040, 0.590), (0.030, 0.582), (-0.050, 0.582)], 0.003, 2), 0.0016, "metal-paint-gray", 0.0005, "xz", y0 - 0.0010, **D))
    p += [box("latch", (0.213, y0 - 0.020, 0.566), (0.229, y0 + 0.002, 0.655), BLK, bevel=0.005, **D), rod((0.205, y0 - 0.009, 0.640), (0.237, y0 - 0.009, 0.640), 0.0075, SIL, 14, **D), box("k", (0.180, y0 - 0.0075, 0.700), (0.243, y0 + 0.002, 0.752), BLK, bevel=0.006, **D)]
    p += [screw((u, y0 - 0.0003, w), (0, -1, 0), 0.0045, SIL, 12) for u, w in ((-0.030, 0.750), (0.236, 0.682), (-0.040, 0.600), (0.195, 0.576))]
    # motor and its end cap at the right, dust port behind, power cord wound on two hooks
    m = V((0.250, -0.020, 0.655)); p.append(turned([(0.060, 0), (0.060, 0.030), (0.056, 0.036), (0.056, 0.060), (0.050, 0.070), (0.030, 0.076), (0, 0.076)], m, (1, 0, 0), GRA, 28, **D))
    for k in range(5): p.append(box("v", m + V((0.0745, -0.030, -0.024 + k * 0.011)), m + V((0.0775, 0.030, -0.019 + k * 0.011)), BLK, bevel=0.001, **D))
    p += [box("m", (0.248, -0.175, 0.600), (0.292, -0.085, 0.735), BLK, bevel=0.010, **D), box("m", (0.248, 0.045, 0.595), (0.300, 0.150, 0.720), BLK, bevel=0.010, **D), turned([(0.022, 0), (0.024, 0.004), (0.024, 0.016), (0.020, 0.020), (0, 0.020)], (0.290, -0.130, 0.690), (1, 0, 0), GRA, 20, **D)]
    p.append(turned([(0.034, 0), (0.034, 0.036), (0.031, 0.037), (0.029, 0.036), (0.029, 0.010), (0, 0.010)], (0.060, y1 - 0.004, 0.610), (0, 1, 0), BLK, 28, **D))
    for z in (0.600, 0.715): p.append(box("hook", (-0.186, 0.010, z - 0.010), (-0.160, 0.060, z + 0.010), BLK, bevel=0.004, **D))
    loop = [V((-0.180 - 0.004 * k, 0.035 + s * (0.032 + 0.002 * k), zz)) for k in range(4) for s, zz in ((-1, 0.600 - 0.012), (-1, 0.727), (1, 0.727), (1, 0.588))]; p.append(pipe(loop + [V((-0.194, 0.0, 0.575)), V((-0.186, -0.020, 0.560))], 0.0042, RUB, bend=0.026, segments=6, steps=3, **D))
    return p


def frame():
    p = []; r = 0.0150
    for s, y in ((-1, -0.236), (1, 0.246)):                # roll frame around the housing
        p.append(pipe([(-0.186, y, 0.772), (-0.186, y, 0.526), (0.274, y, 0.526), (0.274, y, 0.772)], r * 0.92, TUBE, bend=0.045, segments=14, steps=6)); p += [box("lug", (x - 0.020, min(y, y - s * 0.028) - 0.004, 0.758), (x + 0.020, max(y, y - s * 0.028) + 0.004, 0.768), TAB, bevel=0.002) for x in (-0.186, 0.274)]
    for x in (-0.125, 0.215): p.append(rod((x, -0.236, 0.526), (x, 0.246, 0.526), r * 0.80, TUBE, 12))
    # stand: two long side tubes that rise to a handle at the left and bend down at the right
    ya, yb = -0.222, 0.232; z = 0.494; p.append(pipe([(0.470, ya, 0.330), (0.375, ya, z), (-0.330, ya, z), (-0.525, ya + 0.004, 0.768), (-0.525, yb - 0.004, 0.768), (-0.330, yb, z), (0.375, yb, z), (0.470, yb, 0.330)], 0.0160, TUBE, bend=0.060, segments=16, steps=6))
    for y in (ya, yb):
        p.append(turned([(0, 0), (0.0150, 0), (0.0175, 0.003), (0.0175, 0.022), (0.0165, 0.023)], V((0.4715, y, 0.3275)), V((0.375 - 0.470, 0, z - 0.330)), BLK, 16, **D))
        for x0, x1 in ((-0.105, -0.055), (0.168, 0.216)): p.append(rod((x0, y, z), (x1, y, z), 0.0192, BLK, 18, **D))
        for x in (-0.125, 0.215): p.append(box("clip", (x - 0.018, y - 0.021 if y > 0 else y - 0.010, z + 0.010), (x + 0.018, y + 0.010 if y > 0 else y + 0.021, z + 0.036), BLK, bevel=0.004, **D))
    p.append(rod((-0.525, -0.085, 0.768), (-0.525, 0.095, 0.768), 0.0195, RUB, 18, **D))
    # legs: one pair runs down to the wheels, the other to the feet; both turn on a bolt where they cross
    W, F = 0.0915, 0.030; A0, A1, B0, B1 = V((-0.150, 0, z - 0.004)), V((0.375, 0, W)), V((0.250, 0, z - 0.004)), V((-0.400, 0, F)); da, db = A1 - A0, B1 - B0; t = ((B0.x - A0.x) * db.z - (B0.z - A0.z) * db.x) / (da.x * db.z - da.z * db.x); C = A0 + da * t
    for s, y in ((-1, ya + 0.034), (1, yb - 0.034)):
        o = V((0, y, 0)); q = V((0, y + s * -0.030, 0)); p.append(rod(A0 + o, A1 + o, 0.0145, TUBE, 14)); m = B0 + db * 0.42; p.append(rod(B0 + q, m + q, 0.0118, SIL, 14)); p.append(rod(m + q, B1 + q, 0.0145, TUBE, 14)); p.append(rod(m + q - db.normalized() * 0.018, m + q + db.normalized() * 0.018, 0.0175, BLK, 16, **D))
        p.append(rod(C + V((0, y - s * 0.050, 0)), C + V((0, y + s * 0.022, 0)), 0.0060, SIL, 10, **D)); p += hexbolt(C + V((0, y + s * 0.0150, 0)), (0, s, 0), 0.0085, 0.006)
        for a, yy in ((A0, y), (B0, y - s * 0.030)): p.append(box("ear", a + V((-0.020, yy - 0.019, -0.016)), a + V((0.020, yy + 0.019, 0.010)), TUBE, bevel=0.003))
        for x in (A0.x, B0.x): p.append(rod((x, y + s * 0.034, z - 0.003), (x, y - s * 0.050, z - 0.003), 0.0080, TUBE, 10))
        # wheel
        w = V((A1.x, y + s * 0.040, W + 0.0013)); p.append(turned([(W * 0.72, -0.021), (W * 0.95, -0.021), (W, -0.015), (W, 0.015), (W * 0.95, 0.021), (W * 0.72, 0.021), (W * 0.70, 0.012), (W * 0.70, -0.012)], w, (0, 1, 0), RUB, 40, **D)); p.append(turned([(0, -0.024), (0.020, -0.024), (0.023, -0.020), (0.023, 0.020), (0.020, 0.024), (0, 0.024)], w, (0, 1, 0), BLK, 24, **D)); p.append(turned([(0.0095, 0.024), (0.0095, 0.028), (0.006, 0.031), (0, 0.031)], w, (0, s, 0), SIL, 14, **D))
        for k in range(36): a = 2 * math.pi * k / 36; e = V((math.cos(a), 0, math.sin(a))); g = V((-e.z, 0, e.x)); u = w + e * (W - 0.0002); rib = [u + g * i * 0.0035 + V((0, j * 0.0165, 0)) + e * h for h in (0, 0.0014) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; p.append(mesh("rib", rib, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], RUB, **D))
        hub = []
        for k in range(5): a = 2 * math.pi * (k + 0.25) / 5; hub.append([(w.x + 0.071 * W / 0.092 * q_ * math.cos(a + d_), w.z + 0.071 * W / 0.092 * q_ * math.sin(a + d_)) for q_, d_ in ((0.42, -0.36), (0.86, -0.46), (0.90, -0.2), (0.90, 0.2), (0.86, 0.46), (0.42, 0.36))][::-1])
        p.append(plate(circle(w.x, w.z, W * 0.735, 40), 0.018, BLK, 0, "xz", w.y - 0.009, holes=hub, **D))
    p.append(rod((A1.x, ya - 0.004, W), (A1.x, yb + 0.004, W), 0.0075, SIL, 12, **D)); e = -db.normalized(); p.append(pipe([V((B1.x, ya + 0.004, F - 0.008)), V((B1.x, yb - 0.004, F - 0.008))], 0.0145, TUBE, bend=0, segments=14))
    for y in (ya + 0.002, yb - 0.002): p.append(turned([(0.0165, -0.020), (0.0220, -0.018), (0.0220, 0.018), (0.0165, 0.020)], (B1.x, y, 0.0221), (0, 1, 0), RUB, 20, **D))
    # gas strut and brace between the leg pairs
    m = 0.020; p += [rod(A0 + da * 0.13 + V((0, m, 0)), A0 + da * 0.13 + V((0.150, m, -0.215)), 0.0115, BLK, 14, **D), rod(A0 + da * 0.13 + V((0.140, m, -0.200)), A0 + da * 0.82 + V((0, m, 0)), 0.0050, SIL, 10, **D)]
    for t_ in (0.13, 0.82): q = A0 + da * t_; p.append(rod(q + V((0, ya + 0.034, 0)), q + V((0, yb - 0.034, 0)), 0.0100, TUBE, 12))
    return p


def build():
    fuse("table", table() + rails(), "shell"); fuse("housing", housing(), "dynamic"); fuse("stand", frame(), "dynamic")
