"""Outdoor heat pump with one fan behind a square wire guard. Shared by the tall and the low one. The fan is its own object and turns around Y."""
import sys
from bl.common import *
from porchkit import *

IVORY, WHITE = "enamel-ivory-outdoor", "enamel-white-outdoor"
UP = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))    # (x, y, z) drawn flat becomes (x, -z, y): z is the distance toward the visitor


def unit(W, Z0, H, cover):
    """W: width. Z0: height of the stand. H: total height. cover: raised service cover at the right, otherwise a recessed grip."""
    hw, hd = W / 2, 0.185; z0, z1 = Z0, H; h = z1 - z0; zc = (z0 + z1) / 2; p = []; f = -hd
    R = 0.285 if h > 0.62 else 0.27; cx, cz = -hw + 0.045 + 0.305, z0 + 0.045 + 0.290; n = 64                 # fan opening
    def rect(x0, x1, a, b, r, y, m=n):                                   # rounded rectangle in the plane of the front, points at the angles of the fan circle
        o = outline((x1 - x0) / 2, (b - a) / 2, r, m // 4 - 1); return [((x0 + x1) / 2 + x, y, (a + b) / 2 + z) for x, z in o]
    def circ(r, y): return [(cx + r * math.cos(t), y, cz + r * math.sin(t)) for t in (math.radians(-90 + 360 / n * (k + 0.5)) for k in range(n))]
    body = loft_("body", [rect(-hw, hw, z0, z1 - 0.02, 0.012, hd - 0.004)[::1], rect(-hw, hw, z0, z1 - 0.02, 0.014, f + 0.010), rect(-hw + 0.0030, hw - 0.0030, z0 + 0.003, z1 - 0.023, 0.013, f + 0.003), rect(-hw + 0.010, hw - 0.010, z0 + 0.010, z1 - 0.030, 0.010, f), circ(R + 0.012, f), circ(R + 0.003, f + 0.003), circ(R, f + 0.012), circ(R, f + 0.060)], IVORY, angle=28); p.append(body)
    dark = loft_("well", [circ(R, f + 0.060), circ(R + 0.004, f + 0.150)], "plastic-black-matte", cap=False); p.append(dark); bm = bmesh.new(); face = bm.faces.new([bm.verts.new(v) for v in circ(R + 0.004, f + 0.150)]); face.normal_flip(); o = finish("coil", bm, "coil-fins-aluminum", "shell", fix=False); world_uv(o); p.append(o)
    # back and left side: fins behind a coarse guard
    p.append(box("back", (-hw + 0.012, hd - 0.012, z0 + 0.012), (hw - 0.012, hd - 0.004, z1 - 0.032), "coil-fins-aluminum", 0)); p.append(box("left coil", (-hw - 0.0012, f + 0.090, z0 + 0.050), (-hw + 0.004, hd - 0.030, z1 - 0.070), "coil-fins-aluminum", 0)); fr = 0.012
    for a, b in (((f + 0.078, z0 + 0.038), (hd - 0.018, z0 + 0.050)), ((f + 0.078, z1 - 0.070), (hd - 0.018, z1 - 0.058)), ((f + 0.078, z0 + 0.050), (f + 0.090, z1 - 0.070)), ((hd - 0.030, z0 + 0.050), (hd - 0.018, z1 - 0.070))): p.append(box("trim", (-hw - 0.0030, a[0], a[1]), (-hw + 0.003, b[0], b[1]), IVORY, 0.0010))
    for k in range(9): z = z0 + 0.085 + k * (h - 0.19) / 8; p.append(rod("guard", [(-hw - 0.0035, f + 0.086, z), (-hw - 0.0035, hd - 0.024, z)], 0.0011, IVORY, 5, role="shell"))
    for k in range(3): y = f + 0.130 + k * 0.075; p.append(rod("guard", [(-hw - 0.0050, y, z0 + 0.044), (-hw - 0.0050, y, z1 - 0.064)], 0.0011, IVORY, 5, role="shell"))
    # top cover: folded sheet with ribs along it, screws in its front lip
    L = [(f - 0.0045, z1 - 0.0420), (f - 0.0045, z1 - 0.0070), (f - 0.0020, z1 - 0.0022), (f + 0.0040, z1 - 0.0002)]
    for k in range(5): y = f + 0.045 + k * 0.064; L += [(y, z1 - 0.0002), (y + 0.006, z1 + 0.0044), (y + 0.019, z1 + 0.0044), (y + 0.025, z1 - 0.0002)]
    L += [(hd - 0.0020, z1 - 0.0002), (hd + 0.0025, z1 - 0.0022), (hd + 0.0045, z1 - 0.0070), (hd + 0.0045, z1 - 0.0420), (hd + 0.0030, z1 - 0.0420), (hd + 0.0030, z1 - 0.0080), (f - 0.0030, z1 - 0.0080), (f - 0.0030, z1 - 0.0420)]
    L = [(y, z - 0.0045) for y, z in L]; p.append(extrude("top", L, W + 0.0060, IVORY, axis="x", at=-hw - 0.0030, angle=20))
    for s in (-1, 1): x = s * (hw + 0.0030); p.append(box("side lip", (min(x, x + s * 0.0014), f - 0.0040, z1 - 0.0460), (max(x, x + s * 0.0014), hd + 0.0040, z1 - 0.0050), IVORY, 0.0005))
    for x in (-hw + 0.055, -hw * 0.30, hw * 0.28, hw - 0.055): p += screw((x, f - 0.0044, z1 - 0.0340), (0, -1, 0), 0.0046, "metal-aluminum-satin", cross=True, role="shell")
    # seam beside the fan panel
    xs = cx + 0.335; p.append(box("seam", (xs - 0.0011, f - 0.0004, z0 + 0.004), (xs + 0.0011, f + 0.002, z1 - 0.0470), "plastic-black-matte", 0))
    for z in (z0 + 0.018, zc, z1 - 0.060): p += screw((xs + 0.014, f, z), (0, -1, 0), 0.0040, "metal-aluminum-satin", cross=True, role="shell")
    if cover:
        c = prism("cover", [(-0.001, 0.0880, (h - 0.130) / 2, 0.016), (0.0110, 0.0870, (h - 0.132) / 2, 0.016), (0.0150, 0.0840, (h - 0.138) / 2, 0.016), (0.0165, 0.0790, (h - 0.148) / 2, 0.014)], IVORY, corner=6); turn_all([c], Matrix.Translation((xs + 0.022 + 0.088, f, zc - 0.012)) @ UP); world_uv(c); p.append(c); xg, zg, base = xs + 0.110, zc + 0.045, f - 0.0165
    else: xg, zg, base = xs + 0.085, z1 - 0.165, f
    # grip: a frame around a dark slot with a lip that hangs into it
    g = hoop("grip", [(-0.0060, -0.0005), (-0.0055, 0.0012), (-0.0040, 0.0018), (0.0, 0.0012), (0.0008, -0.0006)], 0.038, 0.013, 0.005, IVORY); s_ = prism("slot", [(0.0001, 0.038, 0.013, 0.005), (0.0004, 0.038, 0.013, 0.005)], "plastic-black-matte"); lip = box("lip", (-0.0370, 0.0015, 0.0004), (0.0370, 0.0120, 0.0010), IVORY, 0.0002); turn_all([g, s_, lip], Matrix.Translation((xg, base, zg)) @ UP); p += [g, s_, lip]
    # right side: valve cover with a rounded front, and two valves under it
    p.append(extrude("valves", [(f + 0.060, z0 + 0.030), (f + 0.200, z0 + 0.030), (f + 0.200, z0 + 0.250), (f + 0.180, z0 + 0.275), (f + 0.080, z0 + 0.275), (f + 0.060, z0 + 0.250)], 0.024, IVORY, axis="x", at=hw - 0.001, bevel=0.006, segments=3))
    for y, r in ((f + 0.105, 0.0095), (f + 0.155, 0.0130)): p.append(rod("line", bend([(hw + 0.012, y, z0 + 0.036), (hw + 0.012, y, z0 + 0.010), (hw + 0.010, y + 0.02, z0 - 0.022), (hw - 0.002, y + 0.07, z0 - 0.034), (hw - 0.010, hd - 0.004, z0 - 0.036)], 4), r, "enamel-white-outdoor", 10, role="shell"))
    # wire guard: level wires that bow out, held by upright ones
    gx0, gx1, gz0, gz1 = cx - 0.305, cx + 0.305, cz - 0.290, cz + 0.290; w = []; m = 47
    for k in range(m):
        t = k / (m - 1); z = gz0 + 0.012 + (gz1 - gz0 - 0.024) * t; e = min(t, 1 - t); inn = 0.020 * max(0, 1 - e / 0.05) ** 2; out = f - 0.004 - 0.020 * min(1, (e + 0.012) / 0.09) ** 0.6; a, b = gx0 + inn, gx1 - inn
        w.append(rod("wire", [(a, f + 0.001, z), (a + 0.003, (f + out) / 2, z), (a + 0.018, out, z), (b - 0.018, out, z), (b - 0.003, (f + out) / 2, z), (b, f + 0.001, z)], 0.00125, IVORY, 5, role="shell"))
    for k in range(8):
        x = gx0 + 0.055 + k * (gx1 - gx0 - 0.110) / 7; yo = f - 0.0222; w.append(rod("upright", [(x, f + 0.001, gz0), (x, f - 0.010, gz0 + 0.004), (x, yo, gz0 + 0.045), (x, yo, gz1 - 0.045), (x, f - 0.010, gz1 - 0.004), (x, f + 0.001, gz1)], 0.0016, IVORY, 5, role="shell"))
    w.append(rod("rim", [(x, f - 0.0015, z) for x, y, z in rect(gx0 - 0.002, gx1 + 0.002, gz0 - 0.002, gz1 + 0.002, 0.030, 0, 32)], 0.0022, IVORY, 6, role="shell", closed=True))
    for x, z in ((gx0 + 0.012, gz0 + 0.012), (gx1 - 0.012, gz0 + 0.012), (gx0 + 0.012, gz1 - 0.012), (gx1 - 0.012, gz1 - 0.012)): w += screw((x, f, z), (0, -1, 0), 0.0050, "metal-aluminum-satin", cross=True, high=0.003, role="shell")
    # fan: three wide blades that sweep forward, a hub, and the bracket behind it
    blades = []
    for b in range(3):
        G = []
        for i in range(8):
            t = i / 7; r = 0.050 + (R - 0.062) * t; a0 = 0.95 * t ** 1.3; wide = 1.05 - 0.10 * t; row = []
            for j in range(8): u = j / 7; a = 2 * math.pi * b / 3 + a0 + wide * (u - 0.5) * (1 - 0.18 * (t > 0.9)); depth = 0.052 * (u - 0.5) * (1 - 0.35 * t) + 0.010 * math.sin(math.pi * u); row.append((cx + r * math.cos(a), f + 0.075 + depth, cz + r * math.sin(a)))
            G.append(row)
        blades.append(sheet("blade", G, "plastic-white-satin" if (ROOT / "materials/plastic-white-satin").exists() else WHITE, thick=0.0026, role="dynamic", angle=60))
    blades.append(place(turned("hub", [(0.058, -0.030), (0.058, 0.020), (0.054, 0.030), (0.030, 0.037), (0.014, 0.039), (0.012, 0.043), (0, 0.044)], WHITE, 36, role="dynamic"), (cx, f + 0.072, cz), (0, -1, 0))); fan = fuse("fan", blades); fan["role"] = "dynamic"; fan.data.transform(Matrix.Translation((-cx, -(f + 0.072), -cz))); fan.location = (cx, f + 0.072, cz)
    for x in (-0.055, 0.055): p.append(box("bracket", (cx + x - 0.012, f + 0.120, cz - R + 0.002), (cx + x + 0.012, f + 0.135, cz + R - 0.002), "metal-black-powder", 0.002))
    p.append(place(turned("motor", [(0.050, 0), (0.050, 0.030), (0.044, 0.038), (0, 0.038)], "metal-black-powder", 28), (cx, f + 0.140, cz), (0, -1, 0)))
    # stand: two bent tubes with rails across, rubber blocks, and caps on the feet
    q = []; r = 0.0130; zt = z0 - 0.016; X = hw - 0.105
    for s in (-1, 1): p.append(box("foot rail", (s * X * 0.86 - 0.024, f + 0.010, z0 - 0.0035), (s * X * 0.86 + 0.024, hd - 0.010, z0 + 0.0005), IVORY, 0.001)); q.append(box("rail", (s * X * 0.86 - 0.016, -hd - 0.012, z0 - 0.0300), (s * X * 0.86 + 0.016, hd + 0.012, z0 - 0.0035), WHITE, 0.003))
    zt = z0 - 0.0300 - r + 0.001; rr = min(0.045, zt * 0.45)
    for y in (-0.150, 0.150):
        q.append(rod("tube", corner_path([(-X - 0.012, y * 1.06, 0.010), (-X, y, zt), (X, y, zt), (X + 0.012, y * 1.06, 0.010)], rr, 5), r, WHITE, 14, role="shell"))
        for s in (-1, 1): q.append(place(turned("cap", [(0, 0), (0.0160, 0), (0.0175, 0.0015), (0.0170, 0.026), (0.0155, 0.028), (0.0125, 0.028)], "plastic-black-matte", 18), (s * (X + 0.012), y * 1.06, 0))); q.append(ribbon("clamp", [(s * X * 0.86, y - 0.018, zt + r + 0.001), (s * X * 0.86, y - r - 0.0015, zt + 0.004), (s * X * 0.86, y - r * 0.7, zt - r * 0.8), (s * X * 0.86, y, zt - r - 0.0015), (s * X * 0.86, y + r * 0.7, zt - r * 0.8), (s * X * 0.86, y + r + 0.0015, zt + 0.004), (s * X * 0.86, y + 0.018, zt + r + 0.001)], 0.020, 0.0016, "steel-galvanized", bevel=0.0003))
    if zt > 0.25:
        for s in (-1, 1): z = 0.150; k = 1 - (z / zt); q.append(rod("brace", [(s * (X + 0.012 * k), -0.156, z), (s * (X + 0.012 * k), 0.156, z)], 0.0095, WHITE, 12, role="shell"))
    fuse("unit", p); fuse("guard", w); fuse("stand", q)
