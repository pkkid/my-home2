"""Table lamp after the owner's photo: a tall flat box of dark olive bronze with one upright groove, a flared clear block, and a square bell shade of tan silk with piped edges."""
from bl.common import *
from lampkit import *

METAL, DARK = "metal-bronze-olive", "metal-bronze-dark"


def build():
    H, w, d = 0.350, 0.096, 0.045; parts = []
    parts.append(prism("foot", [(0, w + 0.007, d + 0.007), (0.0015, w + 0.0085, d + 0.0085), (0.0085, w + 0.0085, d + 0.0085), (0.0100, w + 0.007, d + 0.007), (0.0102, w + 0.0035, d + 0.0035), (0.0175, w + 0.0035, d + 0.0035), (0.0185, w + 0.0025, d + 0.0025)], METAL, r=0.0012, corner=1))
    g = -0.018                                              # where the groove runs, left of the middle
    for a, b in ((-w, g - 0.0009), (g + 0.0009, w)): parts.append(box("block", (a, -d, 0.0183), (b, d, H), METAL, bevel=0.0012))
    parts.append(box("core", (-w + 0.004, -d + 0.0016, 0.0183), (w - 0.004, d - 0.0016, H - 0.0016), METAL, bevel=0.0005)); fuse("base", parts)
    z = H; s = [(z + 0.0004, 0.0190), (z + 0.0060, 0.0200), (z + 0.0170, 0.0235), (z + 0.0270, 0.0310), (z + 0.0330, 0.0385), (z + 0.0350, 0.0400), (z + 0.0440, 0.0400), (z + 0.0455, 0.0385)]
    prism("crystal", [(a, q, q) for a, q in s], "glass-clear", r=0.0035, corner=1, role="glass", angle=25)
    n = z + 0.0455; metal = [turned("neck", [(0.0040, z - 0.0005), (0.0040, n), (0.0190, n + 0.0002), (0.0195, n + 0.0020), (0.0165, n + 0.0040), (0.0100, n + 0.0060), (0.0085, n + 0.0100), (0.0130, n + 0.0160), (0.0165, n + 0.0220), (0.0165, n + 0.0250), (0.0110, n + 0.0275), (0.0075, n + 0.0290), (0.0075, n + 0.0420)], DARK, segments=24, role="dynamic")]; smooth(metal[0], 38)
    zs = n + 0.085; metal += socket((0, 0, zs), mat=DARK); bulb("bulb", (0, 0, zs + 0.002), size=0.92)
    top = 0.7360; metal += [harp(n + 0.030, top + 0.0005, mat=DARK)] + spider(top, (0.1310, 0.1310), mat=DARK, dip=0.004)
    line = curve([(0.4300, 0.1795), (0.4450, 0.1745), (0.4900, 0.1640), (0.5450, 0.1560), (0.6100, 0.1505), (0.6800, 0.1470), (0.7450, 0.1455)], 16)
    shade, rows = square_shade(line, "fabric-shade-tan", r=0.0045, side=8, corner=3); m = len(rows[0]); per = m // 4; trim = []
    for q in range(4):                                      # piping a finger's width from every corner, on both sides of it
        for k in (6, 7 + 3 + 1): trim.append(rod("piping", [Vector(r[(k + q * per) % m]) + Vector((r[(k + q * per) % m][0], r[(k + q * per) % m][1], 0)).normalized() * 0.0005 for r in rows], 0.0017, "tape-tan", segments=5))
    at = lambda zz: next(a[1] + (b[1] - a[1]) * (zz - a[0]) / (b[0] - a[0]) for a, b in zip(line, line[1:]) if a[0] - 1e-6 <= zz <= b[0] + 1e-6); ring = lambda zz, e=0: [(x, y, zz) for x, y in outline(at(zz) + e, at(zz) + e, 0.0045, side=2, corner=3)]
    for zz in ((0.4302, 0.4345, 0.4390), (0.7360, 0.7405, 0.7449)):
        trim.append(band("hem", [ring(q) for q in zz], "fabric-shade-tan", out=0.0010, thick=0.0009))
        for q in (zz[0] + 0.0003, zz[2]): c = [Vector(p) for p in ring(min(q, 0.7449), 0.0012)]; trim.append(rod("cord", c + [c[0]], 0.0017, "tape-tan", segments=6, caps=False))
    fuse("shade-hems", trim)
    metal.append(prism("finial", [(0.7490, 0.0050, 0.0050), (0.7492, 0.0095, 0.0095), (0.7510, 0.0105, 0.0105), (0.8285, 0.0105, 0.0105), (0.8300, 0.0092, 0.0092)], DARK, r=0.0010, corner=1, role="dynamic")); metal.append(turned("finial-neck", [(0.0035, 0.732), (0.0035, 0.7400), (0.0070, 0.7410), (0.0070, 0.7480), (0.0040, 0.7492)], DARK, segments=14, role="dynamic")); fuse("metal", metal)
