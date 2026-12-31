"""Freestanding electric range: black glass top, black glass oven door with a steel bar, steel drawer, and a leaning steel back panel with five knobs.
The oven is modeled inside: speckled enamel, two racks, broil element, fan cover, light, gasket."""
from appliance import *


def build():
    W, F, B = 0.378, -0.262, 0.310; E = "enamel-oven-speckled"; K = "enamel-black"
    # Body with the oven cavity
    o = lambda y, d=0: (-W + d, W - d, 0.030 + d, 0.8955 - d, 0.003, y); i = lambda y, d=0, r=0.022: (-0.302 + d, 0.302 - d, 0.352 + d, 0.812 - d, r, y)
    body = [loft("body", [o(B), o(F + 0.0015), o(F, 0.0015), i(F), i(F + 0.004, 0.002), i(0.185, 0.004), i(0.205, 0.018, 0.02)], [K, E], mats=[0, 0, 0, 1, 1, 1, 0, 1])]
    for s in (-1, 1):                                          # pressed ledges that carry the racks
        for z in (0.42, 0.487, 0.555, 0.622, 0.69): body.append(sweep("ledge", [(s * 0.301, -0.235, z), (s * 0.301, 0.18, z)], [(0.001 * -s, -0.006), (-0.0085, -0.003), (-0.0085, 0.003), (0.001, 0.006)], E, angle=60, hard=False))
    body += [turn("fan", [(0.082, 0), (0.080, 0.006), (0.074, 0.010), (0.0, 0.012)], E, (0, 0.2048, 0.585), "-y", 36)]
    for r, n in ((0.022, 8), (0.040, 14), (0.058, 20)):
        for q in range(n): a = q * math.tau / n; body.append(turn("hole", [(0, 0.0003), (0.0036, 0.0002)], "rubber-black", (r * math.cos(a), 0.2048 - 0.0119 + 0.0012 * (r / 0.074) ** 2, 0.585 + r * math.sin(a)), "-y", 6))
    body.append(loft("gasket", [i(F - 0.0002, -0.008, 0.028), i(F - 0.0045, -0.010, 0.030), i(F - 0.0055, -0.0135, 0.032), i(F - 0.0045, -0.017, 0.034), i(F - 0.0002, -0.019, 0.036)], "fabric-speaker-black", caps=(False, False), angle=80, hard=False))
    for s in (-1, 1): body += [turn("foot", [(0.016, 0), (0.017, 0.003), (0.008, 0.005), (0.008, 0.032), (0, 0.032)], "rubber-black", (s * 0.33, y, 0), segments=12) for y in (-0.21, 0.26)]
    together("body", body)
    el = wire("broil", rounded([(-0.235, 0.19, 0.792), (-0.235, -0.17, 0.792), (-0.14, -0.17, 0.792), (-0.14, 0.13, 0.792), (-0.047, 0.13, 0.792), (-0.047, -0.17, 0.792), (0.047, -0.17, 0.792), (0.047, 0.13, 0.792), (0.14, 0.13, 0.792), (0.14, -0.17, 0.792), (0.235, -0.17, 0.792), (0.235, 0.19, 0.792)], 0.042, 5), 0.0038, "metal-black", n=8)
    clips = [solid("clip", x - 0.006, x + 0.006, 0.786, 0.808, y - 0.002, y + 0.002, "metal-nickel", r=0.001, e=0.0006, k=1) for x in (-0.1875, 0, 0.1875) for y in (-0.06,)]; together("broil", [el, *clips], "dynamic")
    b = turn("bulb", [(0.0, 0.034), (0.010, 0.032), (0.0165, 0.024), (0.018, 0.012), (0.016, 0.0)], "bulb-warm", (-0.215, 0.2035, 0.735), "-y", 16, role="light"); b["lamp"] = "inside"; turn("bulb-ring", [(0.0185, 0), (0.0245, 0.001), (0.026, 0.005), (0.0215, 0.007), (0.0185, 0.004)], "metal-nickel", (-0.215, 0.2035, 0.735), "-y", 24, role="dynamic")
    # Racks, with a raised stop at the back and the front bar pushed down
    for name, z in (("rack-top", 0.632), ("rack-bottom", 0.497)):
        P = [wire("frame", rounded([(-0.289, -0.222, z - 0.003), (0.289, -0.222, z - 0.003), (0.289, 0.165, z - 0.003), (0.289, 0.178, z + 0.022), (-0.289, 0.178, z + 0.022), (-0.289, 0.165, z - 0.003)], 0.014, 3, closed=True), 0.0031, CHROME, n=7, closed=True)]
        for q in range(23): x = -0.264 + q * 0.024; P.append(wire("bar", [(x, -0.222, z - 0.0018), (x, 0.166, z - 0.0018), (x, 0.177, z + 0.020)], 0.0017, CHROME))
        for y in (-0.09, 0.05): P.append(wire("cross", [(-0.289, y, z - 0.0062), (0.289, y, z - 0.0062)], 0.0028, CHROME))
        pivot(together(name, P), (0, 0, z))
    # Top: a black frame with a rolled front edge around the printed glass
    t = lambda z, d, r=0.012: (-0.380 + d, 0.380 - d, -0.310 + d, 0.262 - d * 0.3, r, z)
    top = [loft("rim", [t(0.878, 0.004), t(0.8815, 0.0012), t(0.888, 0), t(0.9065, 0.0), t(0.9120, 0.0018), t(0.9145, 0.006), t(0.9145, 0.0145, 0.008), t(0.9132, 0.0155, 0.008)], K, plane="xy", caps=(True, False))]
    g = quad("glass", [(-0.3648, -0.2948, 0.9134), (0.3648, -0.2948, 0.9134), (0.3648, 0.2583, 0.9134), (-0.3648, 0.2583, 0.9134)], "cooktop-black-print"); together("cooktop", [*top, g])
    # Vent strip between the top and the door
    together("vent", [solid("vent", -0.372, 0.372, 0.8865 - 0.006, 0.8955, -0.296, F, K, r=0.001, e=0.0008, k=1)])
    # Oven door, hinged at the bottom
    H = (0, -0.300, 0.300); y0, y1 = -0.314, -0.2685; d = lambda y, a, r=0.005: (-0.374 + a, 0.374 - a, 0.2885 + a, 0.8765 - a, r, y); v = lambda y, a=0, r=0.012: (-0.255 + a, 0.255 - a, 0.405 + a, 0.735 - a, r, y)
    door = [loft("door", [v(y1, 0), d(y1, 0.030), d(y1, 0.0015), d(y1 - 0.002, 0), d(y0 + 0.008, 0)], [K], caps=(False, False)), loft("face", [d(y0 + 0.0078, 0.0), d(y0 + 0.0012, 0.0), d(y0, 0.0014), v(y0, 0)], GLOSS, caps=(False, False)), loft("well", [v(y0, 0), v(y1, 0)], "plastic-black-matte", caps=(False, False))]
    for x in (-0.31, 0.31): door += [solid("slot", x - 0.012 - 0.03 + q * 0.02, x - 0.012 - 0.03 + q * 0.02 + 0.013, 0.874, 0.8767, -0.300, -0.285, "rubber-black", r=0.0005, e=0.0004, k=1) for q in range(4)]
    hy, hz = -0.358, 0.858; prof = rr(-0.0085, 0.0085, -0.0155, 0.0155, 0.0045, 3); door.append(sweep("bar", [(-0.362, hy, hz), (-0.361, hy, hz), (0.361, hy, hz), (0.362, hy, hz)], prof, STEEL, scale=lambda t: 0.93 if t in (0, 1) else 1))
    for s in (-1, 1): door.append(solid("post", s * 0.334, s * 0.358, hz - 0.0125, hz + 0.0125, y0 + 0.001, hy + 0.006, STEEL, r=0.004, e=0.001, ends=(False, False)))
    screws = [turn("screw", [(0, 0.0014), (0.003, 0.0012), (0.004, 0)], "metal-nickel", (x, y1, z), "y", 10) for x in (-0.33, 0.33) for z in (0.36, 0.60, 0.80)]; pivot(together("oven-door", [*door, *screws]), H)
    pivot(together("oven-door-glass", [pane(-0.2545, 0.2545, 0.4055, 0.7345, y) for y in (y0 + 0.001, y1 - 0.004)]), H, "glass")
    # Storage drawer
    e = lambda y, a, r=0.004: (-0.376 + a, 0.376 - a, 0.058 + a, 0.2805 - a, r, y); dr = [loft("drawer", [e(F + 0.0005, 0), e(-0.306, 0), e(-0.3090, 0.0008), e(-0.310, 0.0030)], STEEL, caps=(False, True)), solid("kick", -0.36, 0.36, 0.012, 0.060, -0.235, -0.22, "plastic-black-matte", r=0.001, e=0.0008, k=1)]; together("drawer", dr)
    # Back panel: steel, leaning back, between black ends
    lo, hi = Vector((0, 0.246, 0.988)), Vector((0, 0.286, 1.262)); up = (hi - lo).normalized(); lean = math.atan2(hi.y - lo.y, hi.z - lo.z); n = Vector((0, -math.cos(lean), math.sin(lean))); mid = (lo + hi) / 2; L = (hi - lo).length
    sec = lambda k: [(lo.y - k, 0.9135), (lo.y - k, 0.986), (lo.y - k + 0.0008, 0.9895), (hi.y - k, 1.2625), (hi.y + 0.0035 - k, 1.2675), (hi.y + 0.010, 1.270), (0.307, 1.270), (0.3095, 1.2675), (0.3095, 0.9135)]
    back = [skin("back", [[Vector((x, y, z)) for y, z in sec(k)] for x, k in ((-0.379, 0), (-0.378, 0.0012), (-0.364, 0.0012), (-0.363, 0), (0.363, 0), (0.364, 0.0012), (0.378, 0.0012), (0.379, 0))], K)]
    P = lambda a, b, c: mid + Vector((a, 0, 0)) + up * b + n * c
    face = [[P(a, b, c) for a, b in rr(-0.3625 + q, 0.3625 - q, -L / 2 + 0.003 + q, L / 2 - 0.002 - q, 0.003, 2)] for c, q in ((0, 0), (0.0022, 0.0002), (0.003, 0.0012))]; back.append(skin("steel", face, STEEL, caps=(False, True)))
    cx = -0.045; bez = [[P(cx + a, b + 0.004, c) for a, b in rr(-0.131 - q, 0.131 + q, -0.046 - q, 0.046 + q, 0.004, 3)] for c, q in ((0.0028, 0.0022), (0.0040, 0.0018), (0.0043, 0.0008), (0.0040, 0))]; back.append(skin("bezel", bez, GLOSS, caps=(False, True)))
    c = P(cx, 0.004, 0.0043); m = marks("range", c.x, c.y, c.z, 0.262, 0.092, lean=lean); back.append(m); together("back-panel", back)
    a = P(cx - 0.0135, 0.004 + 0.017, 0.0047); display([a - Vector((0.0325, 0, 0)) - up * 0.013, a + Vector((0.0325, 0, 0)) - up * 0.013, a + Vector((0.0325, 0, 0)) + up * 0.013, a - Vector((0.0325, 0, 0)) + up * 0.013])
    knobs = []; dash = []
    rot = Matrix.Rotation(math.radians(90) - lean, 4, "X")     # the knob's own z points away from the panel
    for x in (-0.325, -0.262, 0.150, 0.222, 0.296):
        k = lathe("knob", [(0.0245, 0), (0.0250, 0.002), (0.0238, 0.0045), (0.0205, 0.0062), (0.0200, 0.0190), (0.0190, 0.0222), (0.0165, 0.0232), (0, 0.0232)], "plastic-black-satin", segments=28); grip = solid("grip", -0.0042, 0.0042, -0.0195, 0.0195, 0.0225, 0.0315, "plastic-black-satin", r=0.0035, e=0.0016, plane="xy", k=2); line = solid("line", -0.0006, 0.0006, 0.004, 0.0165, 0.0313, 0.0318, "plastic-white", r=0.0003, e=0.0001, plane="xy", k=1); base = lathe("base", [(0.0275, 0), (0.0278, 0.0012), (0.0262, 0.0020), (0.0245, 0.0020)], CHROME, segments=28)
        j = together("knob", [k, grip, line, base]); j.data.transform(Matrix.Translation(P(x, -0.004, 0.003)) @ rot); knobs.append(j)
        for q in range(9): t = math.radians(-120 + 30 * q); r = 0.0345; w = P(x + r * math.sin(t), -0.004 + r * math.cos(t), 0.0033); s = 0.0009 if q != 4 else 0.0016; dash.append(mark("dash", [w + Vector((-s, 0, 0)) - up * s, w + Vector((s, 0, 0)) - up * s, w + Vector((s, 0, 0)) + up * s, w + Vector((-s, 0, 0)) + up * s], "plastic-black-satin"))
    together("knobs", knobs, "dynamic"); together("dashes", dash, "dynamic")
