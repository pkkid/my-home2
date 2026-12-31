"""Two-way coffee maker: black, a single-cup brewer on the left, a glass carafe on the right, steel control panel, and a base with a steel band that steps forward."""
from appliance import *
K, G = "plastic-black-satin", "plastic-black-gloss"


def base_line(d):
    """The foot seen from above: shallow on the left, deeper on the right, joined by a soft S."""
    x0, x1, yl, yr, yb = -0.1175 + d, 0.1175 - d, -0.118 + d, -0.150 + d, 0.148 - d; p = [(x0 + 0.018 * (1 - math.cos(t)), yb - 0.018 * (1 - math.sin(t))) for t in (math.radians(q) for q in (90, 60, 30, 0))]
    p += [(x0 + 0.030 * (1 - math.cos(t)), yl + 0.030 * (1 - math.sin(t))) for t in (math.radians(q) for q in (0, 18, 36, 54, 72, 90))]
    p += [(x, yl + (yr - yl) * (0.5 - 0.5 * math.cos(math.pi * (x + 0.055) / 0.065))) for x in (-0.055 + 0.065 * i / 8 for i in range(9))]
    p += [(x1 - 0.034 * (1 - math.sin(t)), yr + 0.034 * (1 - math.cos(t))) for t in (math.radians(q) for q in (0, 18, 36, 54, 72, 90))] + [(x1 - 0.018 * (1 - math.cos(t)), yb - 0.018 * (1 - math.sin(t))) for t in (math.radians(q) for q in (0, 30, 60, 90))]
    return p


def build():
    at = lambda d, z: [Vector((x, y, z)) for x, y in base_line(d)]
    P = [skin("base", [at(0.004, 0.004), at(0.001, 0.005), at(0, 0.008), at(0, 0.011), at(-0.0004, 0.0113), at(-0.0004, 0.0300), at(0, 0.0303), at(0.0004, 0.0355), at(0.003, 0.0385), at(0.009, 0.0395)], [K, STEEL], mats=[0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0], angle=40)]
    P += [turn("pad", [(0.009, 0), (0.010, 0.0015), (0.009, 0.006)], "rubber-black", (x, y, 0), segments=12) for x in (-0.09, 0.09) for y in (-0.085, 0.12)]
    r = lambda x0, x1, y0, y1, d, z, c: (x0 + d, x1 - d, y0 + d, y1 - d, c, z)
    tower = lambda d, z: r(-0.112, 0.112, 0.045, 0.146, d, z, (0.012, 0.012, 0.020, 0.020)); P.append(loft("tower", [tower(0, 0.039), tower(0, 0.262)], K, plane="xy", caps=(False, False)))
    # head over the carafe
    c = (0.034, 0.046, 0.022, 0.022); q = lambda d, z: r(-0.032, 0.1165, -0.112, 0.148, d, z, tuple(max(v - d, 0.002) for v in c)); P.append(loft("head", [q(0.008, 0.2475), q(0.002, 0.2490), q(0, 0.2530), q(0, 0.3640), q(0.0012, 0.3700), q(0.006, 0.3765), q(0.016, 0.3812), q(0.036, 0.3850)], G, plane="xy", k=8, hard=False, angle=32))
    lid = lambda d, z: r(-0.010, 0.094, -0.070, 0.095, d, z, 0.030); P.append(loft("lid", [lid(0, 0.3825), lid(0, 0.3858), lid(0.0015, 0.3870), lid(0.010, 0.3890), lid(0.024, 0.3898)], G, plane="xy", k=6, hard=False, angle=32))
    # single-cup brewer
    c2 = (0.040, 0.030, 0.012, 0.020); s = lambda d, z: r(-0.1165, -0.0335, -0.090, 0.148, d, z, tuple(max(v - d, 0.002) for v in c2)); P.append(loft("single", [s(0.014, 0.2385), s(0.005, 0.2410), s(0.0015, 0.2480), s(0, 0.2560), s(0, 0.3560), s(0.0008, 0.3580), s(0.0022, 0.3585), s(0.0022, 0.3600), s(0.0008, 0.3605), s(0, 0.3630), s(0.001, 0.3760), s(0.004, 0.3805), s(0.012, 0.3830)], G, plane="xy", k=8, hard=False, angle=32))
    P += [solid("tab", -0.090, -0.060, 0.3640, 0.3700, -0.0885, -0.0985, K, r=0.0028, e=0.002), turn("spout", [(0.012, 0.0), (0.0095, -0.010), (0.0085, -0.012), (0.0, -0.0115)], K, (-0.075, -0.045, 0.2395), segments=18), solid("lever", -0.1165, -0.1200, -0.052, -0.030, 0.298, 0.304, K, r=0.002, e=0.001, plane="xy")]
    grate = lambda d, z: r(-0.105, -0.036, -0.092, 0.035, d, z, 0.016); P.append(loft("tray", [grate(0, 0.0390), grate(0, 0.0425), grate(0.0012, 0.0435), grate(0.0035, 0.0435)], K, plane="xy")); P += [solid("slot", -0.096, -0.045, -0.080 + i * 0.012, -0.0755 + i * 0.012, 0.0434, 0.0438, "rubber-black", r=0.002, e=0.0002, plane="xy", k=2) for i in range(9)]
    P.append(lathe("plate", [(0.066, 0.0392), (0.066, 0.0415), (0.0645, 0.0425), (0.060, 0.0420), (0.0, 0.0420)], "metal-black", segments=40)); P[-1].data.transform(Matrix.Translation((0.044, -0.038, 0)))
    # control panel: a steel plate that follows the front
    f = lambda d, y: (-0.0165 + d, 0.0735 - d, 0.2585 + d, 0.3580 - d, 0.0025, y); P.append(loft("panel", [f(0, -0.1115), f(0, -0.1130), f(0.0006, -0.1138)], STEEL, caps=(False, True))); y = -0.1141; cx = 0.0285
    ink = "plastic-charcoal-shell"
    P.append(marks("coffee", cx, -0.11395, 0.3095, 0.084, 0.084, "panel-print-kitchen")) if False else None
    P += [solid("key", cx + sx * 0.0320 - 0.0075, cx + sx * 0.0320 + 0.0075, z - 0.0034, z + 0.0034, -0.1136, -0.1162, G, r=0.0032, e=0.0010) for sx in (-1, 1) for z in (0.3445, 0.3265)]
    P.append(solid("lcd-frame", cx - 0.0200, cx + 0.0200, 0.3215, 0.3500, -0.1136, -0.1146, STEEL, r=0.0025, e=0.0005)); P.append(solid("rule", -0.0145, 0.0715, 0.3118, 0.3123, -0.1136, -0.1140, "metal-black", r=0.0002, e=0.0001, k=1))
    P += [turn("knob", [(0.0092, 0), (0.0092, 0.0016), (0.0080, 0.0022), (0.0078, 0.0085), (0.0068, 0.0098), (0, 0.0100)], G, (cx, -0.1137, 0.2965), "-y", 24), solid("pointer", cx - 0.0007, cx + 0.0007, 0.2985, 0.3035, -0.1236, -0.1240, "plastic-white", r=0.0003, e=0.0001, k=1), turn("power", [(0.0072, 0), (0.0072, 0.0012), (0.0058, 0.0018), (0.0056, 0.0038), (0, 0.0040)], G, (cx, -0.1137, 0.2745), "-y", 20)]
    P += [solid("ink", cx + a - w / 2, cx + a + w / 2, z, z + 0.0009, -0.1138, -0.11395, ink, r=0.0002, e=0.0001, k=1) for a, z, w in ((-0.032, 0.3388, 0.008), (0.032, 0.3388, 0.008), (-0.032, 0.3208, 0.009), (0.032, 0.3208, 0.007), (-0.0215, 0.2920, 0.010), (0.0215, 0.2920, 0.008), (0.0, 0.2650, 0.009))]
    P += [solid("ink", cx + sx * 0.0215 - w, cx + sx * 0.0215 + w, 0.2965, 0.3030, -0.1138, -0.11395, ink, r=0.0004, e=0.0001, k=1) for sx, w in ((-1, 0.0009), (1, 0.0030))]
    together("body", P)
    o = quad("display", [(cx - 0.0175, -0.1150, 0.3240), (cx + 0.0175, -0.1150, 0.3240), (cx + 0.0175, -0.1150, 0.3475), (cx - 0.0175, -0.1150, 0.3475)], "screen-lcd-gray", role="dynamic")
    # carafe
    C = Vector((0.044, -0.038, 0.0425)); shift_ = Matrix.Translation(C); glass = lathe("carafe-glass", [(0.0, 0.0022), (0.030, 0.0018), (0.0455, 0.0012), (0.0515, 0.0030), (0.0560, 0.0080), (0.0625, 0.0300), (0.0655, 0.0520), (0.0650, 0.0720), (0.0610, 0.0960), (0.0545, 0.1180), (0.0500, 0.1300), (0.0490, 0.1400), (0.0500, 0.1450)], GLASS, segments=48, role="glass"); glass.data.transform(shift_); world_uv(glass)
    H = [lathe("band", [(0.0492, 0.126), (0.0530, 0.1262), (0.0540, 0.1280), (0.0530, 0.1520), (0.0520, 0.1540), (0.0480, 0.1545)], K, segments=48), lathe("lid", [(0.0495, 0.1500), (0.0498, 0.1600), (0.0480, 0.1640), (0.0420, 0.1665), (0.0180, 0.1672), (0.0165, 0.1640), (0.0, 0.1635)], G, segments=48), lathe("ring", [(0.0502, 0.0040), (0.0535, 0.0046), (0.0565, 0.0075), (0.0575, 0.0110), (0.0570, 0.0112), (0.0510, 0.0050)], CHROME, segments=48)]
    w = Matrix.Rotation(math.radians(-58), 4, "Z"); ln = path([(0.0520, 0, 0.1500), (0.0700, 0, 0.1530), (0.0860, 0, 0.1440), (0.0935, 0, 0.1200), (0.0930, 0, 0.0850), (0.0890, 0, 0.0500), (0.0850, 0, 0.0310)], 6); grip = sweep("grip", ln, [(b, a) for a, b in rr(-0.0055, 0.0055, -0.0110, 0.0110, 0.0050, 4)], G, up=(0, 1, 0), hard=False, angle=60); grip.data.transform(w); H.append(grip)
    marksteps = []
    for i in range(6):
        z = 0.030 + 0.0148 * i; rr_ = float(np.interp(z, [0.008, 0.030, 0.052, 0.072, 0.096, 0.118], [0.056, 0.0625, 0.0655, 0.065, 0.061, 0.0545])) + 0.0002; a0 = math.radians(-112); dw = 0.055 if i % 2 else 0.085; V = [Vector((rr_ * math.cos(a0 + s * dw), rr_ * math.sin(a0 + s * dw), z + t)) + C for s, t in ((-1, 0), (1, 0), (1, 0.0009), (-1, 0.0009))]; marksteps.append(mark("scale", V, "plastic-white"))
    for h in H: h.data.transform(shift_)
    together("carafe", H + marksteps, "dynamic")
