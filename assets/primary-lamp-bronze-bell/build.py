"""Bedside lamp."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


import lampkit as L
M = "metal-bronze-dark"


def build():
    prof = [(0, 0), (.074, 0), (.076, .006), (.070, .014), (.058, .020), (.050, .030), (.034, .040), (.022, .050), (.018, .062), (.026, .070), (.028, .078), (.019, .088), (.017, .100), (.024, .125), (.033, .155), (.036, .180), (.031, .215), (.022, .260), (.016, .300), (.014, .330), (.022, .338), (.024, .346), (.017, .354), (.011, .372), (.011, .410), (0, .411)]
    P = [L.turned("base", L.curve(prof, 48)[1:-1], M, segments=28)]
    for k in range(3):
        a = 2 * math.pi * k / 3; line = [(.020, .335), (.040, .352), (.050, .330), (.043, .305), (.030, .285), (.026, .262), (.036, .250)]; P.append(rod("scroll", shapes.bend([(r * math.cos(a), r * math.sin(a), z) for r, z in line], 5), .0034, M, 7))
    zs = .452; P += L.socket((0, 0, zs), mat="metal-brass-antique"); P.append(L.harp(.420, .690, width=.045, mat="metal-brass-antique")); L.bulb("bulb", (0, 0, zs + .002), size=.92, segments=14); P += L.spider(.688, (.062, .062), mat="metal-brass-antique", corners=False, dip=.002)
    f = L.turned("finial", [(.003, .686), (.009, .690), (.006, .696), (.010, .704), (.011, .710), (.006, .717), (0, .720)], M, segments=20); smooth(f, 40); P.append(f)
    line = L.curve([(.425, .200), (.445, .182), (.480, .158), (.530, .131), (.585, .108), (.640, .093), (.690, .084)], 10); rows = []; n = 48
    def r(w, t, k): c = math.cos(math.pi / 8) / math.cos((t + math.pi / 8) % (math.pi / 4) - math.pi / 8); return w * (.55 * c + .45) - (.004 * w / .2) * 0
    for z, w in line: rows.append([(r(w, t, 0) * math.cos(t), r(w, t, 0) * math.sin(t), z) for t in (2 * math.pi * j / n for j in range(n))])
    s = L.shell("shade", rows, "fabric-shade-embroidered", thick=.0012, wrap=True, angle=30); T = []
    for q in range(8): T.append(rod("rib", [Vector(rr[(q * 6) % n]) * 1.0 + Vector((rr[q * 6 % n][0], rr[q * 6 % n][1], 0)).normalized() * .0006 for rr in rows], .0013, "tape-cream", 5))
    for k in (0, -1): T.append(rod("edge", [Vector(p) for p in rows[k]], .0030, "tape-cream", 7, closed=True, caps=False))
    fuse("trim", T); fuse("lamp", P)
