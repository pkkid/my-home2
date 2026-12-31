"""Patio umbrella, closed. The cloth is laid in eight folds, over in one direction, in three tiers, each ending over the next, with a black strap under the middle one. The pole goes into a sleeve in the ground.

It opens (web/src/engine/unfold.ts). Everything that takes part has its origin at the hub and says with the attribute _OPEN where each of its points is
once it is open, measured from the hub, which also rises by RISE as the upper pole slides out of the lower one. In between, points swing around the hub."""
from bl.common import *
from porchkit import *

CLOTH, GRAY = "cloth-canvas-coral", "metal-aluminum-satin"
HUB, RISE = 2.385, 0.46                                                  # height of the hub while closed, and how far it goes up
ACROSS, DROP, SPREAD = 1.37, (0.34, 0.14), 0.86                          # open: half the width at the ribs, how the roof falls, and how much of the length of the folds the spread cloth keeps


def slope(d):
    """Where a point of the spread roof lies that is d meters along the cloth from the hub: how far out, and how far down."""
    u = d * SPREAD / 1.42; return ACROSS * u ** 0.99 if u > 0 else 0.0, DROP[0] * u + DROP[1] * u * u


def roof(d, f, s, up=0.0):
    """The same on the panel after rib f. s: from 0 at that rib to 1 at the next. Between the ribs the cloth is flat, hangs through a little, and its hem curves in."""
    r, z = slope(d); a = math.pi / 4 * s - math.pi / 8; k = 4 * s * (1 - s); u = d / 1.65; r *= math.cos(math.pi / 8) / math.cos(a) * (1 - 0.030 * k * u ** 5); b = math.pi / 4 * (f + s)
    return Vector((r * math.cos(b), r * math.sin(b), up - z - 0.022 * k * u))


def breeze(o, rows, per):
    """The hem stirs a little between the ribs (nod() in web/src/engine/wind.ts): how free each point is, flutter, and its own phase."""
    v = []
    for i in range(rows + 1):
        for f in range(8):
            for j in range(per): s = j / per; v += [0.55 * 4 * s * (1 - s) * (1 - i / rows) ** 2, 0.0, f / 8]
    o.data.attributes.new("_SWAY", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v + v); return o


def opens(o, spread):
    """Writes down where the points of a shape are once the umbrella is open, and moves its origin to the hub."""
    a = o.data.attributes.new("_OPEN", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for p in spread for c in p]); o["role"] = "dynamic"; return o


def hung(name, objs):
    o = fuse(name, objs); o.data.transform(Matrix.Translation((0, 0, -HUB))); o.location = (0, 0, HUB); o["role"] = "dynamic"; return o


def curve(pts, z):
    """Smooth value at z through (z, value) pairs."""
    P = sorted(pts); z = min(max(z, P[0][0]), P[-1][0])
    for i in range(len(P) - 1):
        if z <= P[i + 1][0]:
            t = (z - P[i][0]) / (P[i + 1][0] - P[i][0]); a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            m0 = (c[1] - a[1]) / (c[0] - a[0]) * (c[0] - b[0]); m1 = (d[1] - b[1]) / (d[0] - b[0]) * (c[0] - b[0]); return (2 * t ** 3 - 3 * t * t + 1) * b[1] + (t ** 3 - 2 * t * t + t) * m0 + (-2 * t ** 3 + 3 * t * t) * c[1] + (t ** 3 - t * t) * m1


def folds(name, z0, z1, core, out, lean, rows, seed, per=13, hem=0.02, up=None):
    """core: radius between two folds, out: how far a fold stands out, lean: how far it lies over, all along the height. up: how far a tier stands over the next one when open, from its top to its hem."""
    r = random.Random(seed); amp = [r.uniform(0.82, 1.14) for _ in range(8)]; off = [r.uniform(-0.12, 0.12) for _ in range(8)]; G = []; S = []
    for i in range(rows + 1):
        t = i / rows; row = []; flat = []
        for f in range(8):
            for j in range(per):
                s = j / per                                               # once along a fold: valley, over the fold, back to the next valley
                z = z0 + (z1 - z0) * t; c, o, l = curve(core, z), curve(out, z), curve(lean, z); w = 0.5 - 0.5 * math.cos(2 * math.pi * s); w = w ** 0.85
                a = 2 * math.pi * (f + s) / 8 + off[f] * (1 - t) + l * w * amp[f]; R = c + o * w * amp[f]
                p = Vector((math.cos(a), math.sin(a), 0)); n1 = noise.noise(Vector((p.x * 2.2 + seed, p.y * 2.2, z * 5.0))); n2 = noise.noise(Vector((p.x * 5 + seed, p.y * 5, z * 11.0))); R *= 1 + 0.10 * n1 + 0.045 * n2
                z += (1 - t) ** 4 * (hem * (w - 0.4) + hem * 1.1 * noise.noise(Vector((p.x * 1.4 + 5, p.y * 1.4 + seed, 0.5)))); row.append((R * math.cos(a), R * math.sin(a), z)); flat.append(roof(HUB - z0 - (z1 - z0) * t if t < 1 or name != "top" else 0.022, f, s, (up[0] + (up[1] - up[0]) * (1 - t)) if up else 0.0))
        G.append(row); S.append(flat)
    o = breeze(sheet(name, G, CLOTH, thick=0.0011, wrap=True, angle=70), rows, per); return opens(o, [p for r in S for p in r] + [p - Vector((0, 0, 0.0022)) for r in S for p in r])      # sheet() makes the outer points first, then the inner ones


def build():
    ts, tg = 1.495, 1.235                                                 # heights of the black strap and of the place where the cloth is gathered
    top = folds("top", 2.055, 2.400, [(2.055, 0.066), (2.15, 0.056), (2.26, 0.040), (2.35, 0.026), (2.400, 0.0205)], [(2.055, 0.064), (2.15, 0.048), (2.26, 0.026), (2.35, 0.010), (2.400, 0.0030)], [(2.055, 0.12), (2.2, 0.30), (2.4, 0.3)], 9, 9, per=8, hem=0.016, up=(0.030, 0.064))
    middle = folds("middle", 1.540, 2.085, [(1.540, 0.116), (1.62, 0.115), (1.74, 0.102), (1.88, 0.072), (2.00, 0.044), (2.085, 0.026)], [(1.540, 0.114), (1.62, 0.112), (1.74, 0.092), (1.88, 0.054), (2.00, 0.026), (2.085, 0.008)], [(1.540, 0.16), (1.70, 0.34), (1.9, 0.52), (2.085, 0.45)], 15, 3, per=9, hem=0.055, up=(0.004, 0.034))
    low = folds("low", 0.740, 1.690, [(0.740, 0.104), (0.84, 0.098), (0.98, 0.082), (1.12, 0.062), (tg, 0.046), (1.36, 0.050), (ts, 0.042), (1.690, 0.036)], [(0.740, 0.092), (0.84, 0.086), (0.98, 0.066), (1.12, 0.042), (tg, 0.018), (1.36, 0.022), (ts, 0.014), (1.690, 0.012)], [(0.740, 0.22), (0.95, 0.42), (tg, 0.70), (1.4, 0.55), (1.69, 0.4)], 21, 5, per=9, hem=0.030)
    cloth = [top, middle, low]; p = []; q = []
    # Eight ribs from the hub to the hem, and struts that push them up from a collar on the pole
    def bar(name, closed, spread, r, mat, seg):
        """A thin bar with its points closed and open. Both have the same number of points."""
        a, b = rod(name, closed, r, mat, seg), rod(name, spread, r, mat, seg); at = [v.co.copy() for v in b.data.vertices]; bpy.data.objects.remove(b); return opens(a, at)
    def move(o, by): return opens(o, [v.co - Vector((0, 0, HUB)) + Vector((0, 0, by)) for v in o.data.vertices])
    rib = lambda z: 0.0300 + max(0.0, (1.62 - z) / 0.82) ** 1.25 * 0.050; JOINT, REACH = 1.665, 0.585; jr, jz = slope(HUB - JOINT); low_c = JOINT - REACH; low_o = -jz - math.sqrt(REACH ** 2 - (jr - 0.034) ** 2)
    for f in range(8):
        a, b = 2 * math.pi * (f + 0.5) / 8 + 0.10, 2 * math.pi * f / 8; d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((math.cos(b), math.sin(b), 0)); zs = [2.355, 2.15, 1.90, JOINT, 1.40, 1.15, 0.95, 0.795]
        at = lambda z: e * slope(HUB - z)[0] + Vector((0, 0, -slope(HUB - z)[1] - 0.009))
        p.append(bar("rib", [d * rib(z) + Vector((0, 0, z)) for z in zs], [at(z) for z in zs], 0.0040, "metal-black-powder", 6)); end = d * rib(0.795) + Vector((0, 0, 0.795)); prof = [(0, -0.026), (0.0045, -0.025), (0.0062, -0.021), (0.0062, 0.004), (0.004, 0.006)]
        tip = place(turned("tip", prof, "plastic-black-satin", 10), end, Vector((0, 0, 1)) - d * 0.15); far = place(turned("tip", prof, "plastic-black-satin", 10), at(0.795), at(0.95) - at(0.795)); spots = [v.co.copy() for v in far.data.vertices]; bpy.data.objects.remove(far); p.append(opens(tip, spots))
        p.append(bar("strut", [d * 0.0275 + Vector((0, 0, low_c)), d * 0.0262 + Vector((0, 0, JOINT - 0.02))], [e * 0.034 + Vector((0, 0, low_o)), e * jr + Vector((0, 0, -jz - 0.016))], 0.0034, "metal-black-powder", 6))
    p.append(move(turned("collar", [(0.0194, low_c - 0.040), (0.0290, low_c - 0.039), (0.0310, low_c - 0.036), (0.0310, low_c + 0.004), (0.0290, low_c + 0.008), (0.0194, low_c + 0.009)], "plastic-black-satin", 24), low_o - low_c + HUB))
    p.append(move(turned("hub", [(0.0168, 2.326), (0.0250, 2.327), (0.0265, 2.330), (0.0240, 2.362), (0.0168, 2.364)], "plastic-black-satin", 24), 0.0))
    p.append(move(turned("upper pole", [(0.0163, 1.500), (0.0163, 2.386)], GRAY, 28), 0.0))
    p.append(move(turned("finial", [(0.0163, 2.386), (0.0235, 2.388), (0.0240, 2.392), (0.0235, 2.398), (0.0150, 2.402), (0.0130, 2.408), (0.0165, 2.416), (0.0180, 2.426), (0.0160, 2.437), (0.0090, 2.446), (0, 2.450)], GRAY, 28), 0.0))
    # black strap under the middle tier, and a tie of the same cloth lower down
    strap = []
    for z, R, wide, mat in ((ts, 0.0585, 0.028, "rubber-black"), (tg, 0.0665, 0.012, CLOTH)):
        g = [((R + 0.0020 * math.sin(3 * a + 1) + 0.0012 * math.sin(8 * a)) * math.cos(a), (R + 0.0020 * math.sin(3 * a + 1) + 0.0012 * math.sin(8 * a)) * math.sin(a), z + 0.004 * math.sin(a + 0.6)) for a in (2 * math.pi * i / 56 for i in range(57))]; strap.append(ribbon("strap", g, wide, 0.0020, mat, up=(0, 0, 1)))
    a0, R, z = -1.25, 0.0615, ts; strap.append(ribbon("tail", [((R + k) * math.cos(a0 + d), (R + k) * math.sin(a0 + d), z - e) for d, k, e in ((-0.5, 0, 0), (-0.2, 0.0012, 0), (0.1, 0.0015, 0.001), (0.35, 0.003, 0.004), (0.62, 0.012, 0.012))], 0.028, 0.0020, "rubber-black", up=(0, 0, 1)))
    # lower pole, which the upper one slides out of, and the ground sleeve
    q = [turned("pole", [(0.0190, 0.02), (0.0190, 2.060), (0.0182, 2.0625), (0.0166, 2.063)], GRAY, 28)]
    q.append(turned("sleeve", [(0.052, 0.0), (0.052, 0.004), (0.050, 0.006), (0.0275, 0.007), (0.0265, 0.010), (0.0265, 0.250), (0.0255, 0.253), (0.0192, 0.253)], "metal-black-powder", 32)); q += [rod("screw", [(0, -0.024, 0.205), (0, -0.043, 0.205)], 0.0040, "steel-galvanized", 10), place(turned("grip", [(0.006, 0), (0.0145, 0.001), (0.0155, 0.003), (0.0155, 0.010), (0.0140, 0.012), (0, 0.012)], "plastic-black-satin", 9), (0, -0.042, 0.205), (0, -1, 0))]
    hung("canopy", cloth); hung("frame", p); hung("strap", strap); fuse("pole", q)
