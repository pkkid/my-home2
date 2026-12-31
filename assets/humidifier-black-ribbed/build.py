"""Black air humidifier after the owner's photo: fine upright ribs over the whole front, a glossy slanted strip with five touch keys above them,
and an open well with slats in the top. The case is dull, only the strip shines. No brand on it."""
from kidkit import *

W, D, H = 0.19, 0.12, 0.60; CASE, DARK = "plastic-black-dull", "rubber-black"
SLOPE = [(0.5230, 0.1885, 0.1130, 0.024), (0.5760, 0.1860, 0.1010, 0.024), (0.5900, 0.1800, 0.0930, 0.022), (0.5975, 0.1720, 0.0850, 0.018)]      # the glossy strip leans back and rounds over the top


def key(n, x):
    """One round touch key: a thin ring with a small sign in it, printed in light gray."""
    a, b = Vector((x, -0.1130, 0.5230)), Vector((x, -0.1010, 0.5760)); up = (b - a).normalized(); out = up.cross(Vector((1, 0, 0))).normalized(); out = out if out.y < 0 else -out; mid = a.lerp(b, 0.42) + out * 0.0016
    at = lambda r, t: mid + Vector((1, 0, 0)) * (r * math.cos(t)) + up * (r * math.sin(t)); full = 2 * math.pi; arc = lambda r, t0, t1, k=8: [at(r, math.radians(t0 + (t1 - t0) * i / k)) for i in range(k + 1)]
    line = lambda pts, closed=False: rod("key", pts, 0.00032, "plastic-gray-shell", 4, closed=closed); o = [line([at(0.0075, full * i / 28) for i in range(28)], True)]
    if n == 0: o += [line(arc(0.0036, 130, 410, 14)), line([at(0.0012, math.pi / 2), at(0.0046, math.pi / 2)])]                          # on and off
    if n == 1: o += [line([mid, at(0.0030, full * i / 4 + 0.35), at(0.0046, full * i / 4 + 0.85)]) for i in range(4)]                      # fan
    if n == 2: o += [line([p - up * 0.0028 for p in arc(r, 45, 135, 6)]) for r in (0.0022, 0.0042, 0.0062)]                                # wireless
    if n == 3: o += [line(arc(0.0040, 60, 300, 12) + [mid - Vector((0.0006, 0, 0)), at(0.0040, math.radians(60))])]                       # night
    if n == 4: o += [line([mid + up * 0.0048, *[mid - up * 0.0012 + (at(0.0032, math.radians(20 - 220 * i / 10)) - mid) for i in range(11)]], True)]      # water
    return o


def build():
    parts = [prism("case", [(0.010, 0.180, 0.104, 0.022), (0.016, 0.1865, 0.1105, 0.024), (0.05, 0.1885, 0.1125, 0.025), (0.5225, 0.1890, 0.1125, 0.026), (0.5755, 0.1865, 0.1005, 0.025), (0.5895, 0.1800, 0.0925, 0.022), (0.5970, 0.1720, 0.0845, 0.018), (0.5985, 0.1690, 0.0815, 0.017), (0.5970, 0.1660, 0.0785, 0.016), (0.5640, 0.1600, 0.0740, 0.015)], CASE, 0.02, 6)]
    parts[0].data.transform(Matrix.Translation((0, 0.0075, 0)))
    parts.append(prism("strip", [(z, w + 0.0012, d + 0.0012, r) for z, w, d, r in [(SLOPE[0][0] + 0.001, *SLOPE[0][1:]), *SLOPE[1:]]], "plastic-black-gloss", 0.02, 6)); o = parts[-1]
    bm = bmesh.new(); bm.from_mesh(o.data); cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -0.078, 0), plane_no=(0, 1, 0), clear_outer=True); bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.98], context="FACES"); bm.to_mesh(o.data); bm.free(); o.data.transform(Matrix.Translation((0, 0.0075 - 0.0005, 0)))
    for i in range(43):                                      # pitch 8.6 mm. The outer ones follow the round corners back
        x = -0.1806 + 0.3612 * i / 42; over = max(0, abs(x) - 0.163); y = -0.1078 + 0.026 - math.sqrt(0.026 ** 2 - over ** 2)
        parts.append(bar("rib", [(x, y, 0.017), (x, y, 0.5215)], 0.0046, 0.0100, CASE, r=0.0010, corner=1, ease=0.0012))
    parts.append(box("behind-ribs", (-0.166, -0.1062, 0.018), (0.166, -0.1040, 0.5205), DARK, 0))
    for i in range(33): x = -0.150 + 0.300 * i / 32; parts.append(bar("slat", [(x, -0.064, 0.5790), (x, 0.030, 0.5790)], 0.0120, 0.0026, CASE, across=(0.35, 0, 0.94), r=0.0010, corner=1, ease=0))
    parts.append(box("slat-rail", (-0.158, 0.030, 0.565), (0.158, 0.034, 0.586), CASE, 0.0008)); parts.append(box("grip", (-0.050, 0.0790, 0.5715), (0.050, 0.0812, 0.5905), DARK, 0.0006))
    for a in (-1, 1): parts.append(box("back-seam", (a * 0.1893 - 0.0006, 0.0495, 0.03), (a * 0.1893 + 0.0002, 0.0510, 0.55), DARK, 0))
    parts.append(prism("foot", [(0, 0.160, 0.088), (0.002, 0.163, 0.091), (0.0125, 0.163, 0.091)], DARK, 0.02, 5))
    keys = [q for n in range(5) for q in key(n, -0.050 + 0.0345 * n)]
    for q in keys: q.data.transform(Matrix.Translation((0, 0.0075 - 0.0005, 0)))
    fuse("humidifier", parts + keys)["role"] = "dynamic"      # ribs are finer than a light map
