"""Slim brass lamp: stepped square foot, thin turned column, square tapered shade in warm tan."""
from bl.common import *
from lightkit import *
B, F = "metal-brass-antique", "fabric-shade-tan"


def build():
    P = [prism("foot", [(0, .062, .062), (.010, .062, .062), (.014, .058, .058), (.020, .054, .054), (.024, .046, .046), (.034, .040, .040), (.044, .026, .026), (.050, .022, .022)], B, r=.003)]
    col = [(.020, .049), (.024, .052), (.024, .058), (.015, .064), (.011, .072), (.015, .082), (.019, .096), (.018, .112), (.012, .126), (.014, .130), (.014, .136), (.0095, .142), (.0110, .200), (.0120, .270), (.0100, .318), (.0150, .324), (.0150, .331), (.0100, .336), (.0130, .350), (.0145, .362), (.0095, .376), (.0055, .382), (0, .383)]; c = turned("column", col, B, segments=28, role="dynamic"); smooth(c, 34); P.append(c)
    zs = .455; P += socket((0, 0, zs), mat="metal-brass"); P.append(turned("stem", [(.0042, .380), (.0042, zs - .040)], "metal-brass", segments=12, role="dynamic")); bulb("bulb", (0, 0, zs + .002), size=.80); top = .5960; P += [harp(.425, top + .0004, width=.040, mat="metal-brass")] + spider(top, (.0555, .0555), mat="metal-brass", dip=.004)
    line = [(.410 + .190 * i / 6, .1150 - .0550 * (i / 6) ** .92) for i in range(7)]; shade, rows = square_shade(line, F, r=.004, side=6); w = lambda z: float(np.interp(z, [q[0] for q in line], [q[1] for q in line])); trim = []
    for zz in ((.4100, .4140, .4180), (.5920, .5960, .6000)): trim.append(band("tape", [[(x, y, q) for x, y in outline(w(q), w(q), .004, side=2, corner=3)] for q in zz], "tape-tan", out=.0012, thick=.0012))
    fuse("shade-trim", trim); k = turned("finial", [(.003, .594), (.004, .598), (.009, .601), (.005, .605), (.009, .612), (.007, .619), (0, .622)], B, segments=18, role="dynamic"); smooth(k, 40); P.append(k); fuse("metal", P)
