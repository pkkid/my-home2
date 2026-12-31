"""Primary bath vanity: a dark bow front with real carving. A frieze with a flower and sweeping leaves, a door with a scrolled cartouche, stepped base moldings.
Everything follows one curved line, see bow.py. Open on top, the counter closes it."""
from bl.common import *
from bathkit import *
from bow import *

M = "wood-brown-black"; Z1, Z2, Z3, TOP = 0.176, 0.640, 0.697, 0.857                              # base, waist molding from Z2 to Z3, frieze above it
DOOR = 0.236; DZ0, DZ1 = Z1 + 0.006, Z2 - 0.006


def groove(at, w=0.0014, deep=0.004): return lambda s: -deep if abs(abs(s) - at) < w else 0.0
def cuts(at, w=0.0014): return [k * (at + d) for k in (-1, 1) for d in (-w - 0.0008, -w + 0.0002, w - 0.0002, w + 0.0008)]


def door():
    """Flat stiles, a raised bead around a sunk field."""
    side, rail = 0.050, 0.008; prof = [(0.0, -0.003), (0.0004, 0.0022), (0.0016, 0.0036), (0.018, 0.0036), (0.0190, 0.0050), (0.0215, 0.0078), (0.0245, 0.0084), (0.0272, 0.0070), (0.0290, 0.0030), (0.0302, 0.0008), (0.034, 0.0006)]; d_, h_ = zip(*prof)
    def height(s, z): a, b = DOOR - abs(s), min(z - DZ0, DZ1 - z); a2 = a if a < 0.002 else max(0.002, a - side + 0.012); b2 = b if b < 0.002 else max(0.002, b - rail + 0.004); return float(np.interp(min(a2, b2), d_, h_))
    half = [DOOR - (d if d < 0.002 else d + side - 0.012) for d in d_] + [DOOR - 0.03]; s = np.unique(np.round([k * v for v in half for k in (-1, 1)] + list(np.linspace(-0.155, 0.155, 13)), 5)); zz = [d if d < 0.002 else d + rail - 0.004 for d in d_]; z = np.unique(np.round([DZ0 + d for d in zz] + [DZ1 - d for d in zz] + list(np.linspace(DZ0 + 0.06, DZ1 - 0.06, 6)), 5)); return field("door", s, z, height, M)


GROW = 1.12                                                   # the cartouche fills most of the sunk field


def cartouche():
    o = (0.0, (DZ0 + DZ1) / 2 + 0.002); b = 0.0006; out = []; k = dict(base=b, mat=M, origin=o)
    out.append(shell((0, 0.088), 9, math.radians(112), lambda t: 0.062 - 0.016 * abs(t) ** 1.5, 0.0125, notch=0.17, curl=0.12, **k)); out.append(boss((0, 0.087), 0.0125, 0.0150, **k))                   # shell on top
    out.append(shell((0, -0.006), 9, math.radians(98), lambda t: 0.060 - 0.019 * abs(t) ** 1.4, 0.0125, notch=0.18, curl=0.16, **k)); out.append(shell((0, -0.012), 9, math.radians(98), lambda t: 0.054 - 0.013 * abs(t) ** 1.4, 0.0120, aim=math.pi, notch=0.18, curl=0.16, **k))      # flower in the middle, two fans back to back
    out += [stroke([(0.001, 0.030), (0.0025, 0.012), (-0.0025, -0.020), (-0.001, -0.046)], [0.003, 0.010, 0.012, 0.010, 0.003], [0.010, 0.0160, 0.0165, 0.0150, 0.008], n=9, section=GROOVED, **k)]
    out.append(shell((0, -0.108), 5, math.radians(80), lambda t: 0.043 - 0.012 * abs(t), 0.0110, aim=math.pi, notch=0.26, curl=0.25, **k)); out.append(boss((0, -0.109), 0.0095, 0.0125, **k))                                # pendant
    for f in (-1, 1):
        q = dict(flip=f, **k)
        out.append(stroke([(0.1130, 0.050), (0.1200, 0.070), (0.1190, 0.098), (0.1060, 0.121), (0.0860, 0.1260), (0.0690, 0.113), (0.0680, 0.094), (0.0790, 0.076), (0.0930, 0.053), (0.1020, 0.026), (0.1020, -0.001), (0.0900, -0.021), (0.0740, -0.0215), (0.0680, -0.009), (0.0755, 0.0005), (0.0810, -0.0055)],
                          [0.012, 0.019, 0.0165, 0.0135, 0.0125, 0.0105, 0.0095, 0.0088, 0.0088, 0.0095, 0.0105, 0.0108, 0.0100, 0.0085, 0.0070, 0.0050], [0.004, 0.0085, 0.0100, 0.0100, 0.0092, 0.0085, 0.0085, 0.0090, 0.0095, 0.0090, 0.0060], n=46, section=GROOVED, **q))         # the ear, running on into the side scroll
        out.append(stroke([(0.0980, 0.074), (0.1010, 0.090), (0.0930, 0.103), (0.0830, 0.0985)], [0.004, 0.010, 0.010, 0.003], [0.003, 0.0070, 0.0075, 0.002], n=9, **q))                                                                        # leaf inside the ear
        out.append(stroke([(0.0080, 0.092), (0.0220, 0.079), (0.0400, 0.079), (0.0560, 0.091), (0.0690, 0.101)], [0.005, 0.0085, 0.0085, 0.0080, 0.006], [0.005, 0.0085, 0.0085, 0.0080, 0.005], n=14, section=GROOVED, **q))                        # link from the shell
        out.append(stroke([(0.0300, 0.079), (0.0330, 0.063), (0.0270, 0.051)], [0.005, 0.0085, 0.002], [0.006, 0.0070, 0.002], n=8, **q)); out.append(stroke([(0.0440, 0.082), (0.0400, 0.097), (0.0470, 0.109)], [0.004, 0.0085, 0.002], [0.005, 0.0065, 0.002], n=8, **q))
        for a, e, w in (((0.1010, 0.012), (0.1190, 0.0230), 0.0095), ((0.1010, -0.004), (0.1255, -0.0060), 0.0105), ((0.0960, -0.018), (0.1160, -0.0320), 0.0095)): mid = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2 + 0.004); out.append(stroke([a, mid, e], [0.004, w, w * 0.8, 0.0015], [0.006, 0.0075, 0.0065, 0.0015], n=8, section=VEINED, **q))
        out.append(stroke([(0.1080, -0.046), (0.1150, -0.058), (0.1080, -0.076), (0.0910, -0.092), (0.0690, -0.098), (0.0470, -0.0950), (0.0290, -0.0990), (0.0150, -0.111)], [0.004, 0.0100, 0.0110, 0.0100, 0.0088, 0.0088, 0.0095, 0.0080, 0.005], [0.004, 0.0090, 0.0100, 0.0095, 0.0085, 0.0085, 0.0090, 0.0070], n=26, section=GROOVED, **q))    # lower scroll
        out.append(stroke([(0.1100, -0.050), (0.1000, -0.043), (0.0950, -0.052), (0.1010, -0.058)], [0.006, 0.0075, 0.0070, 0.004], [0.007, 0.0090, 0.0090, 0.005], n=10, **q)); out.append(stroke([(0.0520, -0.096), (0.0500, -0.082), (0.0580, -0.071)], [0.004, 0.0090, 0.002], [0.005, 0.0070, 0.002], n=8, **q))
        out.append(shell((0.0780, -0.110), 3, math.radians(82), lambda t: 0.032 - 0.003 * abs(t), 0.0100, aim=math.radians(172), notch=0.34, curl=0.35, **q)); out.append(boss((0.0780, -0.113), 0.0060, 0.0090, **q))                                                                                # bud under the scroll
    for c in out:                                          # drawn once at 1:1, then spread along the bow
        for v in c.data.vertices:
            a = math.atan2(v.co.x, R + FRONT - v.co.y); r = math.hypot(v.co.x, R + FRONT - v.co.y); s = a * GROW; v.co = (r * math.sin(s), R + FRONT - r * math.cos(s), o[1] + (v.co.z - o[1]) * GROW)
    return out


def frieze():
    o = (0.0, 0.779); b = 0.0; k = dict(base=b, mat=M, origin=o); out = [shell((0, 0), 6, math.radians(180), lambda t: 0.0290, 0.0100, notch=0.24, **k), shell((0, 0), 8, math.radians(180), lambda t: 0.0165, 0.0135, notch=0.20, **k)]; out.append(boss((0, 0), 0.0062, 0.0150, **k))
    for f in (-1, 1):
        q = dict(flip=f, **k)
        for P, w in (([(0.018, 0.006), (0.034, 0.018), (0.052, 0.0290)], 0.0150), ([(0.018, -0.008), (0.032, -0.018), (0.050, -0.0230)], 0.0140), ([(0.020, 0.0), (0.040, 0.004), (0.0640, 0.0060)], 0.0150)): out.append(stroke(P, [0.005, w, w * 0.85, 0.0015], [0.005, 0.0090, 0.0080, 0.0015], n=9, section=VEINED, **q))
        for i in range(7):                                     # leaves that wind around the stem like a rope, each over the next
            x = 0.049 + 0.0205 * i; g = 1 - 0.055 * i; y = 0.0035 - 0.0011 * i; out.append(stroke([(x - 0.010, y - 0.0200 * g), (x + 0.0070, y - 0.0180 * g), (x + 0.0205, y - 0.0050 * g), (x + 0.0260, y + 0.0110 * g), (x + 0.0220, y + 0.0235 * g)], [0.005, 0.0170 * g, 0.0235 * g, 0.0195 * g, 0.0030], [0.003, 0.0085, 0.0110, 0.0095, 0.0020], n=13, section=GROOVED, tilt=0.30, **q))
        for P, w in (([(0.186, -0.004), (0.203, 0.004), (0.216, 0.0040), (0.2270, 0.0120)], 0.0100), ([(0.186, -0.007), (0.204, -0.005), (0.2300, -0.0070)], 0.0100), ([(0.184, -0.011), (0.200, -0.016), (0.2180, -0.0240)], 0.0095)): out.append(stroke(P, [0.006, w, w * 0.8, 0.0015], [0.006, 0.0080, 0.0065, 0.0015], n=10, section=VEINED, **q))
    return out


def side(sign):
    """Sunk panel in each flat side."""
    a, b = POST + 0.034, LEN - 0.040; w, h = b - a, Z2 - Z1 - 0.062; rings = [(0.0, 0.0004), (0.0008, 0.0030), (0.0030, 0.0042), (0.0060, 0.0036), (0.0085, 0.0010), (0.0100, 0.0004)]; pts = [[(sign * (W + o), on(sign * (a + b) / 2)[1] + sign * x, (Z1 + Z2) / 2 + z) for x, z in rrect(w - 2 * i, h - 2 * i, 0.0015, 1)] for i, o in rings]; return turned_out(loft("side", pts, M, angle=38))


def build():
    s = stations(cuts(DOOR + 0.0028, 0.0024) + cuts(ARC - 0.018)); g1, g2 = groove(DOOR + 0.0028, 0.0024, 0.010), groove(ARC - 0.018, 0.0014, 0.0025); body = [band("body", [(0, Z1 - 0.01), (0, Z2 + 0.01)], M, s=s, detail=lambda t: min(g1(t), g2(t)))]
    q = stations(cuts(0.262)); body.append(band("frieze", [(0, Z3 - 0.008), (0, TOP)], M, s=q, detail=groove(0.262, 0.0014, 0.0030)))
    body.append(band("base", [(0.016, 0.0), (0.0165, 0.002), (0.0165, 0.076), (0.0190, 0.0785), (0.0255, 0.0800), (0.0290, 0.0850), (0.0300, 0.0920), (0.0290, 0.0990), (0.0250, 0.1045), (0.0205, 0.1060), (0.0200, 0.1085), (0.0225, 0.1110), (0.0238, 0.1170), (0.0228, 0.1235), (0.0190, 0.1290), (0.0150, 0.1305), (0.0145, 0.1335), (0.0165, 0.1370), (0.0168, 0.1430), (0.0145, 0.1500), (0.0100, 0.1550), (0.0060, 0.1580), (0.0050, 0.1700), (0.0030, 0.1752), (-0.002, 0.1762)], M, soft=0.022))
    body.append(band("waist", [(-0.001, Z2 - 0.003), (0.0040, Z2), (0.0050, Z2 + 0.004), (0.0070, Z2 + 0.0085), (0.0140, Z2 + 0.0110), (0.0185, Z2 + 0.0125), (0.0250, Z2 + 0.0165), (0.0290, Z2 + 0.0230), (0.0300, Z2 + 0.0300), (0.0285, Z2 + 0.0370), (0.0240, Z2 + 0.0425), (0.0170, Z2 + 0.0450), (0.0120, Z2 + 0.0460), (0.0070, Z2 + 0.0490), (0.0035, Z2 + 0.0540), (-0.001, Z2 + 0.0580)], M, soft=0.022))
    body.append(door()); body += [side(-1), side(1)]
    for o in body: world_uv(o); grain(o, "z" if o.name.startswith(("body", "door", "side")) else "x", len(o.name) * 3 + 1)
    carve = cartouche() + frieze(); [world_uv(o) for o in carve]; rail = [box("rail", (-W + 0.004, D - 0.022, Z1), (W - 0.004, D - 0.002, TOP), M, bevel=0)]
    fuse("cabinet", body + rail); fuse("carving", carve); u = -DOOR + 0.024; p0, p1 = on(u, 0.0036), on(u, 0.05); t = (p1 - p0) / np.linalg.norm(p1 - p0); metal = "metal-bronze-dark"
    parts = [turned("knob", [(0.0085, -0.001), (0.0085, 0.0012), (0.0068, 0.0025), (0.0048, 0.0050), (0.0044, 0.0100), (0.0060, 0.0130), (0.0118, 0.0150), (0.0145, 0.0168), (0.0150, 0.0185), (0.0140, 0.0200), (0.0105, 0.0215), (0.0095, 0.0212), (0.0060, 0.0232), (0, 0.0240)], metal, segments=24, at=(*p0, 0.392), toward=(*t, 0))]
    parts += [turned("bead", [(0.0016, 0), (0.0014, 0.0009), (0.0008, 0.0014), (0, 0.0016)], metal, segments=6, at=(*(p0 + t * 0.0196 + np.array([-t[1], t[0]]) * 0.0122 * math.cos(a)), 0.392 + 0.0122 * math.sin(a)), toward=(*t, 0)) for a in np.linspace(0, 2 * math.pi, 15)[:-1]]
    for z in (DZ0 + 0.055, DZ1 - 0.055):
        for d, l in ((0, 0.040),): c = on(DOOR + 0.0025, 0.0046); parts.append(turned("hinge", [(0, -l / 2 - 0.004), (0.0022, -l / 2 - 0.0035), (0.0015, -l / 2), (0.0034, -l / 2), (0.0034, l / 2), (0.0015, l / 2), (0.0022, l / 2 + 0.0035), (0, l / 2 + 0.004)], metal, segments=12, at=(*c, z)))
    fuse("metal", parts, "dynamic")
