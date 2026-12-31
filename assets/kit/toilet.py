"""Two-piece toilets of glazed china: pedestal with the trapway showing on its sides, open rim, real bowl with water, seat and lid on hinges, tank with a loose lid."""
from bathkit import *
CHINA, SEAT, CHROME = "porcelain-white", "acrylic-white", "metal-chrome-polished"; N = 72


def egg(yf, hw, ym, hb, yb, n=N):
    """Seen from above: round nose in front, widest at ym, then a narrower trunk toward the wall."""
    f = ym - yf; nose = [(hw * 0.985 * math.sin(a) ** (2 / 2.15), ym - f * math.cos(a) ** (2 / 2.15)) for a in (math.radians(d) for d in (12, 26, 40, 54, 68, 80))]
    right = [(0, yf)] + nose + [(hw * 0.985, ym + (yb - ym) * 0.10), (hw * 0.80 + hb * 0.2, ym + (yb - ym) * 0.33), (hb * 1.02, ym + (yb - ym) * 0.56), (hb, yb - 0.035), (hb * 0.90, yb - 0.006), (hb * 0.6, yb)]
    P = spline(right + [(0, yb)] + [(-x, y) for x, y in right[:0:-1]], n); return P


def ring(yf, hw, yb, n=N, k=1.0):                              # opening, seat, and lid: an egg with a rounder back
    m = yf + (yb - yf) * 0.55; pw = 2 + 0.9 * k; right = [(hw * math.sin(a) ** (2 / 2.15), m - (m - yf) * math.cos(a) ** (2 / 2.15)) for a in (math.radians(d) for d in (0, 12, 26, 40, 54, 68, 80, 90))] + [(hw * math.cos(a) ** (2 / pw), m + (yb - m) * math.sin(a) ** (2 / pw)) for a in (math.radians(d) for d in (14, 30, 46, 60, 74))]
    return spline(right + [(0, yb)] + [(-x, y) for x, y in right[:0:-1]], n)



def bowl(D, rim, back):
    f = -D / 2 + 0.004; k = rim / 0.402; yb = back; S = [(0.000, 0.258, 0.120, 0.10, 0.128), (0.016, 0.258, 0.120, 0.10, 0.128), (0.024, 0.260, 0.1175, 0.10, 0.1255), (0.029, 0.265, 0.111, 0.10, 0.114), (0.050, 0.270, 0.103, 0.10, 0.100), (0.085, 0.272, 0.098, 0.09, 0.094), (0.115, 0.268, 0.096, 0.07, 0.092), (0.145, 0.256, 0.098, 0.04, 0.091), (0.175, 0.232, 0.104, 0.00, 0.091), (0.205, 0.196, 0.114, -0.05, 0.092), (0.235, 0.152, 0.127, -0.09, 0.094), (0.265, 0.107, 0.142, -0.12, 0.097), (0.295, 0.067, 0.156, -0.14, 0.100), (0.322, 0.038, 0.167, -0.15, 0.103), (0.345, 0.020, 0.175, -0.155, 0.106), (0.364, 0.009, 0.180, -0.158, 0.108), (0.380, 0.003, 0.183, -0.160, 0.110), (0.392, 0.000, 0.184, -0.160, 0.111), (0.399, 0.0025, 0.1815, -0.160, 0.109), (0.402, 0.0080, 0.176, -0.160, 0.104)]
    trap = [(0.02, 0.10), (0.035, 0.18), (0.075, 0.245), (0.125, 0.265), (0.17, 0.235), (0.195, 0.17), (0.215, 0.10), (0.26, 0.055)]; trap = spline(trap, 40, closed=False); rows = []
    for z, df, hw, ym, hb in S:
        row = []
        for x, y in egg(f + df, hw, ym, hb, yb):
            d = min(math.hypot(y - a, z - b) for a, b in trap); g = 0.019 * math.exp(-(d / 0.050) ** 2); q = max(0, min(1, (abs(x) / hb - 0.45) / 0.5)); side = q * q * (3 - 2 * q); row.append((x + math.copysign(g * side * min(1, z / 0.03), x) if abs(x) > 1e-4 else x, y, z * k))
        rows.append(row)
    ins = [(0.402, 0.0480, 0.132, 0.048), (0.4005, 0.0510, 0.129, 0.046), (0.394, 0.0530, 0.127, 0.045), (0.378, 0.0500, 0.130, 0.047), (0.362, 0.0530, 0.128, 0.046), (0.335, 0.0700, 0.119, 0.042), (0.300, 0.1000, 0.104, 0.034), (0.265, 0.1400, 0.086, 0.024), (0.235, 0.1800, 0.068, 0.012), (0.205, 0.2140, 0.052, -0.004), (0.175, 0.2420, 0.037, -0.018), (0.150, 0.2560, 0.028, -0.028)]
    for z, df, hw, b in ins: rows.append(lay(ring(f + df, hw, b, k=min(1, hw / 0.12)), z * k))
    o = loft("bowl", rows, CHINA, last=True, angle=80); o.data.set_sharp_from_angle(angle=math.radians(80)); s = sum(p.normal.z * p.area for p in o.data.polygons if abs(p.center.z - 0.402 * k) < 0.002)
    if s < 0: o.data.flip_normals()
    harden(o, 80); w = loft("water", [lay(ring(f + 0.1860, 0.0650, 0.0095, k=0.6), 0.2290 * k), lay(ring(f + 0.205, 0.050, -0.005, k=0.5), 0.2289 * k)], "glass-clear", last=True, role="glass", angle=80)
    if sum(p.normal.z * p.area for p in w.data.polygons) < 0: w.data.flip_normals()
    return o


def seat_and_lid(D, rim, hinge, hw=0.186):
    f = -D / 2; b = hinge - 0.012; z = rim + 0.0035; n = N
    top = [(0.004, 0.0), (0.0008, 0.0030), (0.0, 0.0070), (0.0010, 0.0115), (0.0040, 0.0150), (0.0100, 0.0170), (0.0250, 0.0172)]
    R = [lay(ring(f + i, hw - i, b - i), z + h) for i, h in top]; inner = [(0.0445, 0.0150), (0.0490, 0.0110), (0.0510, 0.0060), (0.0500, 0.0010), (0.0470, 0.0)]; R += [lay(ring(f + i, hw - i, b - i * 1.25), z + h) for i, h in inner]; R.append(R[0])
    seat = loft("seat", R, SEAT, angle=70); bm = bmesh.new(); bm.from_mesh(seat.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(seat.data); bm.free(); smooth(seat, 70); feet = [stack("foot", [([(sx * 0.150 + x, f + 0.13 + y) for x, y in oval(0.008, 0.016, 12)], h) for h in (rim, z + 0.001)], SEAT) for sx in (-1, 1)]; seat = fuse("seat", [seat] + feet, "dynamic")
    z += 0.0195; dome = lambda i: 0.0145 + 0.0045 * (1 - (1 - min(1, i / 0.16)) ** 2); L = [(0.0050, 0.0), (0.0010, 0.0014), (-0.0005, 0.0045), (0.0, 0.0085), (0.0025, 0.0118), (0.0065, 0.0136), (0.0120, dome(0.012))] + [(i, dome(i)) for i in (0.03, 0.06, 0.10, 0.14, 0.17)]
    base = ring(f, hw, b - 0.001); cy = f + 0.55 * (b - f); shrink = lambda i: ring(f + i, hw - i, b - 0.001 - i) if i < 0.013 else [(x * (1 - (i - 0.012) / (hw - 0.012)), cy + (y - cy) * (1 - (i - 0.012) / (hw - 0.012))) for x, y in ring(f + 0.012, hw - 0.012, b - 0.013)]
    lid = loft("lid", [lay(shrink(i), z + h) for i, h in L], SEAT, first=True, last=True, angle=70); lugs = [box("lug", (sx * 0.075 - 0.013, hinge - 0.022, z + 0.001), (sx * 0.075 + 0.013, hinge + 0.004, z + 0.0105), SEAT, bevel=0.003) for sx in (-1, 1)]; lid = fuse("lid", [lid] + lugs, "dynamic")
    axis = (0, hinge, rim + 0.018); pivot(seat, axis); pivot(lid, axis)
    return [turned("hinge", [(0.0155, 0), (0.0160, 0.003), (0.0160, 0.013), (0.0140, 0.0165), (0, 0.0175)], SEAT, segments=20, at=(sx * 0.075, hinge + 0.010, rim)) for sx in (-1, 1)]


def tank(W, D, H, deep, outline_, bottom, taper=0.80):
    """outline_(half width, front, back): the plan. The body gets narrower toward the bottom."""
    yb = D / 2 - 0.012; yf = yb - deep; rows = []; top = H - 0.040
    for t, z in ((0.0, bottom), (0.004, bottom + 0.0004), (0.02, bottom + 0.006), (0.05, bottom + 0.018), (0.12, bottom + 0.045), (0.3, bottom + 0.11), (0.6, bottom + 0.2), (1.0, top)):
        round_ = {0.0: 0.030, 0.004: 0.020, 0.02: 0.007, 0.05: 0.0015}.get(t, 0.0); s = taper + (1 - taper) * min(1, (z - bottom) / (top - bottom)) ** 0.75; hw = (W / 2 - 0.013) * s - round_; rows.append(lay(outline_(hw, yf + 0.012 + (1 - s) * 0.085 + round_, yb - (1 - s) * 0.02 - round_), z))
    body = loft("tank", rows, CHINA, first=True, last=True, angle=50); lid = [(0.012, H - 0.0385), (0.0030, H - 0.0383), (0.0005, H - 0.0365), (0.0, H - 0.0330), (0.0, H - 0.0130), (0.0015, H - 0.0070), (0.0055, H - 0.0025), (0.0120, H - 0.0006), (0.0220, H), (0.05, H)]
    cover = loft("cover", [lay(outline_(W / 2 - i, yf + i, yb + 0.004 - i), z) for i, z in lid], CHINA, first=True, last=True, angle=50); return [body, cover], yf + 0.012


def supply(D, x, bottom):
    """Shut-off valve at the wall and a braided hose up to the tank."""
    y = D / 2; z = 0.16; v = [turned("plate", [(0.030, 0), (0.029, 0.004), (0.018, 0.009), (0.0095, 0.010), (0.0095, 0.045), (0.0125, 0.046), (0.0125, 0.066), (0, 0.067)], CHROME, segments=24, at=(x, y, z), toward=(0, -1, 0)), stack("grip", [([(x + a, y - 0.080 + b) for a, b in oval(0.018, 0.0065, 16)], h) for h in (z - 0.010, z + 0.010)], CHROME, role="dynamic", angle=40), turned("nut", [(0.0085, 0), (0.0105, 0.001), (0.0105, 0.015), (0.0080, 0.017)], CHROME, segments=6, at=(x, y - 0.056, z + 0.010))]; v[1].data.update()
    line = spline([(x, y - 0.056, z + 0.02), (x - 0.012, y - 0.055, z + 0.075), (x + 0.012, y - 0.075, z + 0.150), (x + 0.02, y - 0.090, bottom - 0.004)], 14, closed=False); v += [rod("hose", line, 0.0050, "metal-aluminum-satin", 8), turned("nut", [(0.014, -0.022), (0.016, -0.020), (0.016, -0.002), (0.012, 0)], "plastic-white", segments=10, at=(x + 0.02, y - 0.090, bottom + 0.002))]; return v
