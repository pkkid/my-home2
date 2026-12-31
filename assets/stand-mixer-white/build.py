"""Tilt-head stand mixer: white bullet head on a curved column, steel band and hub cap, flat beater, steel bowl with a handle."""
from appliance import *
Q = "enamel-mixer-white"
# along the head from back to front: y, half width, top, bottom
HEAD = [(0.1800, 0.004, 0.292, 0.284), (0.1785, 0.017, 0.306, 0.270), (0.1740, 0.030, 0.321, 0.256), (0.1650, 0.0415, 0.334, 0.243), (0.1500, 0.0505, 0.3450, 0.2325), (0.1250, 0.0565, 0.3530, 0.2260), (0.0900, 0.0590, 0.3575, 0.2235), (0.0400, 0.0590, 0.3580, 0.2235), (-0.0100, 0.0575, 0.3555, 0.2250), (-0.0600, 0.0545, 0.3510, 0.2280), (-0.1000, 0.0505, 0.3450, 0.2325), (-0.1300, 0.0455, 0.3380, 0.2385), (-0.1500, 0.0400, 0.3305, 0.2455), (-0.1610, 0.0350, 0.3240, 0.2515), (-0.1670, 0.0300, 0.3180, 0.2575), (-0.1690, 0.0265, 0.3140, 0.2615)]


def at(y):
    a = np.array(HEAD)[::-1]; return [float(np.interp(y, a[:, 0], a[:, i])) for i in (1, 2, 3)]


def across(y, z):
    """Half the width of the head at a height."""
    w, t, b = at(y); c, h = (t + b) / 2, (t - b) / 2; q = min(abs(z - c) / h, 1); return w * (1 - q ** 2.35) ** (1 / 2.35)


def build():
    rings = []; n = 48
    for y, w, t, b in HEAD: f = lambda c: math.copysign(abs(c) ** (2 / 2.35), c); rings.append([Vector((w * f(math.cos(a)), y, (t + b) / 2 + (t - b) / 2 * f(math.sin(a)))) for a in (i * math.tau / n for i in range(n))])
    P = [skin("head", rings, Q, hard=False, angle=60)]
    ys = [y for y, *_ in HEAD if -0.1675 < y < 0.166]
    for z0, z1, mat, off in ((0.2660, 0.2790, "metal-chrome-brushed", 0.0009), (0.2625, 0.2660, "plastic-black-satin", 0.0009)):
        for s in (-1, 1): R = [[Vector((s * (across(y, z) + o), y, z)) for z, o in ((z0, -0.0006), (z0 + 0.0004, off), ((z0 + z1) / 2, off), (z1 - 0.0004, off), (z1, -0.0006))] for y in ys]; P.append(skin("band", R, mat, caps=(False, False), hard=False, angle=40)) if False else P.append(strip(R, mat, s))
    y = -0.1690; P += [turn("hub", [(0.0245, -0.002), (0.0245, 0.0050), (0.0235, 0.0062), (0.0205, 0.0066), (0.0195, 0.0060), (0.0170, 0.0060), (0.0155, 0.0095), (0.0, 0.0105)], "metal-chrome-polished", (0, y, 0.2885), "-y", 40)]
    P += [turn("hub-screw", [(0.0050, 0), (0.0050, 0.012), (0.0085, 0.0130), (0.0095, 0.0150), (0.0095, 0.0235), (0.0085, 0.0250), (0, 0.0255)], "plastic-black-satin", (0.0470, -0.128, 0.292), "x", 20)]
    for s, yy in ((-1, 0.020), (1, 0.020)):                      # speed lever and head lock
        x = s * across(yy, 0.247); P += [solid("slit", yy - 0.024, yy + 0.024, 0.2445, 0.2495, x - s * 0.002, x + s * 0.0010, "rubber-black", r=0.002, e=0.0002, plane="yz"), turn("knob", [(0.0035, -0.004), (0.0035, 0.008), (0.0070, 0.0095), (0.0085, 0.0130), (0.0082, 0.0180), (0.0060, 0.0215), (0, 0.0225)], "plastic-black-satin", (x, yy + 0.010, 0.247), "x" if s > 0 else "-x", 18)]
    # column: flares into the foot and into the head
    col = [(0.0290, 0.068, 0.030, 0.172), (0.0320, 0.062, 0.040, 0.1705), (0.0380, 0.0565, 0.0500, 0.1690), (0.0500, 0.0510, 0.0600, 0.1665), (0.0750, 0.0455, 0.0690, 0.1625), (0.1100, 0.0415, 0.0735, 0.1590), (0.1450, 0.0400, 0.0720, 0.1580), (0.1800, 0.0415, 0.0640, 0.1590), (0.2050, 0.0440, 0.0540, 0.1610), (0.2200, 0.0465, 0.0440, 0.1630), (0.2480, 0.0480, 0.0380, 0.1600)]
    P.append(loft("column", [(-w, w, a, b, min(w, (b - a) / 2) * 0.86, z) for z, w, a, b in col], Q, plane="xy", k=8, caps=(False, False), hard=False, angle=60))
    # foot: a wide round front for the bowl, narrower behind
    def foot(d, z):
        r = 0.104 - d; cy = -0.062; w = 0.079 - d; back = 0.174 - d; c = 0.045; out = []
        for i in range(29): a = math.radians(200 + 140 * i / 28 - 0); out.append((r * math.cos(a), cy + r * math.sin(a)))
        s, e = out[-1], (w, 0.075); out += [(s[0] + (e[0] - s[0]) * (3 * t * t - 2 * t ** 3) + 0.004 * math.sin(math.pi * t), s[1] + (e[1] - s[1]) * t) for t in (i / 8 for i in range(1, 9))]
        out += [(w - c + c * math.cos(a), back - c + c * math.sin(a)) for a in (math.radians(90 * i / 7) for i in range(8))]; right = [p for p in out if p[0] > 0]; right.sort(key=lambda p: math.atan2(p[1], p[0]) if False else 0); return right
    def whole(d, z): h = foot(d, z); full = h + [(-x, y) for x, y in reversed(h)]; return [Vector((x, y, z)) for x, y in full]
    P.append(skin("foot", [whole(0.006, 0.004), whole(0.0015, 0.0055), whole(0, 0.0090), whole(0, 0.0200), whole(0.0012, 0.0250), whole(0.0045, 0.0285), whole(0.0100, 0.0300), whole(0.0300, 0.0306)], Q, hard=False, angle=50))
    P += [turn("pad", [(0.010, 0), (0.011, 0.001), (0.010, 0.005)], "rubber-black", (x, y, 0), segments=12) for x, y in ((-0.06, -0.09), (0.06, -0.09), (-0.05, 0.14), (0.05, 0.14))]
    C = (0, -0.062, 0); P.append(turn("plate", [(0.058, 0.0300), (0.058, 0.0325), (0.056, 0.0335), (0.050, 0.0335)], "metal-chrome-brushed", C, segments=40))
    # drive under the head, and the beater
    P += [turn("drive", [(0.0420, 0.2400), (0.0420, 0.2235), (0.0405, 0.2215), (0.0330, 0.2212), (0.0325, 0.2150), (0.0310, 0.2135), (0.0, 0.2135)], "metal-chrome-brushed", C, segments=40), turn("shaft", [(0.0062, 0.2140), (0.0062, 0.1980), (0.0088, 0.1970), (0.0088, 0.1720), (0.0070, 0.1690), (0.0, 0.1690)], "metal-aluminum-satin", (0.016, -0.062, 0), segments=18)]
    bx, by = 0.016, -0.062; out = path([(0, 0.170), (0.030, 0.162), (0.049, 0.138), (0.050, 0.108), (0.038, 0.076), (0.014, 0.055), (0, 0.052)], 5); out = [(p.x, p.y) for p in (Vector((a, b, 0)) for a, b, *_ in out)]; L = [Vector((bx + a, by, b)) for a, b in out] + [Vector((bx - a, by, b)) for a, b in reversed(out[1:-1])]; sec = rr(-0.0035, 0.0035, -0.0040, 0.0040, 0.0022, 3)
    P.append(sweep("beater", L, sec, "metal-aluminum-satin", up=(0, 1, 0), closed=True, hard=False, angle=60)); P += [sweep("rib", path(q, 4), sec, "metal-aluminum-satin", up=(0, 1, 0), hard=False, angle=60) for q in ([(bx, by, 0.168), (bx, by, 0.110), (bx, by, 0.053)], [(bx - 0.049, by, 0.130), (bx, by, 0.108), (bx + 0.049, by, 0.130)], [(bx - 0.036, by, 0.078), (bx, by, 0.088), (bx + 0.036, by, 0.078)])]
    together("mixer", P)
    # bowl
    out = [(0.050, 0.0338), (0.0520, 0.0338), (0.0530, 0.0400), (0.0500, 0.0455), (0.0580, 0.0480), (0.0790, 0.0580), (0.0930, 0.0760), (0.1000, 0.1000), (0.1025, 0.1300), (0.1035, 0.1700), (0.1040, 0.1880), (0.1062, 0.1888), (0.1068, 0.1902), (0.1058, 0.1915), (0.1030, 0.1912), (0.1022, 0.1880), (0.1016, 0.1700), (0.1006, 0.1300), (0.0982, 0.1008), (0.0914, 0.0774), (0.0778, 0.0600), (0.0560, 0.0500), (0.0, 0.0480)]
    S = "steel-brushed"; B = [turn("bowl", smooth_line(out), S, C, segments=64)]; h = path([(-0.1015, 0, 0.1660), (-0.1160, 0, 0.1680), (-0.1330, 0, 0.1620), (-0.1385, 0, 0.1420), (-0.1370, 0, 0.1150), (-0.1290, 0, 0.0930), (-0.1130, 0, 0.0850), (-0.0965, 0, 0.0880)], 5)
    w = Matrix.Translation(C) @ Matrix.Rotation(math.radians(22), 4, "Z"); g = sweep("handle", h, rr(-0.0095, 0.0095, -0.0013, 0.0013, 0.0012, 2), S, up=(0, 1, 0), hard=False, angle=50); g.data.transform(Matrix.Identity(4)); g.data.transform(w); B.append(g); together("bowl", B)


def smooth_line(p):
    """More points along the round part of the bowl."""
    a = path([(r, 0, z) for r, z in p[4:11]], 4); b = path([(r, 0, z) for r, z in p[15:22]], 3); return p[:4] + [(q.x, q.z) for q in a] + p[11:15] + [(q.x, q.z) for q in b] + p[22:]


def strip(R, mat, s):
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in R]
    for a, b in zip(V, V[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]) if s < 0 else (b[i], b[i + 1], a[i + 1], a[i]))
    me = bpy.data.meshes.new("band"); bm.to_mesh(me); bm.free(); o = add("band", me, mat); world_uv(o); smooth(o, 50)
    if o.data.polygons[2].normal.x * s < 0: o.data.flip_normals()
    return o
