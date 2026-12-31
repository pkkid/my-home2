"""Dining room light: a dark wood bar on two black rods, a thin rod along each side of it, three cross pieces, and five open glass cylinders with clear filament bulbs. The ceiling is at height 0."""
from bl.common import *
from tablekit import *


B, WOOD = "metal-black-powder", "wood-walnut-espresso"
XS = (-0.40, -0.20, 0.0, 0.20, 0.40)


def build():
    z0 = -0.730; wood = [board("plank", (-0.445, -0.036, z0 + 0.016), (0.445, 0.036, z0 + 0.032), WOOD, "x", 4, bevel=0.0016)]
    for k, x in enumerate((-0.418, 0.0, 0.418)): wood.append(board("cross", (x - 0.018, -0.115, z0), (x + 0.018, 0.115, z0 + 0.0158), WOOD, "y", 10 + k, bevel=0.0016))
    fuse("wood", wood); m = []
    for y in (-0.078, 0.078):
        m.append(rod("side", [(-0.443, y, z0 + 0.0222), (-0.4415, y, z0 + 0.0222), (0.4415, y, z0 + 0.0222), (0.443, y, z0 + 0.0222)], [0.0048, 0.0062, 0.0062, 0.0048], B, 12))
    for x in (-0.418, 0.0, 0.418):
        for y in (-0.078, 0.078): m.append(place(lathe("nut", [(0, 0.0035), (0.0042, 0.0033), (0.0055, 0.0018), (0.0056, 0)], B, segments=12), (x, y, z0), (0, 0, -1)))
    m.append(slab("canopy", rounded([(-0.150, -0.057), (0.150, -0.057), (0.150, 0.057), (-0.150, 0.057)], 0.004, 3), -0.024, 0.0, B, edge=0.003))
    for x in (-0.095, 0.090):                                  # hanging rods in two lengths, joined by couplings
        m.append(rod("rod", [(x, 0, -0.022), (x, 0, z0 + 0.030)], 0.0058, B, 14))
        for z, r, h in ((-0.030, 0.0105, 0.012), (-0.445, 0.0082, 0.022), (z0 + 0.038, 0.0095, 0.014)): m.append(place(lathe("coupling", [(0, h / 2), (r - 0.0012, h / 2), (r, h / 2 - 0.0012), (r, -h / 2 + 0.0012), (r - 0.0012, -h / 2), (0, -h / 2)][::-1], B, segments=20), (x, 0, z)))
        m.append(place(lathe("cap", [(0, 0.0040), (0.0050, 0.0036), (0.0078, 0.0016), (0.0080, 0)], B, segments=16), (x, 0, z0 + 0.016), (0, 0, -1)))
    m.append(rod("brace", [(-0.114, 0, -0.455), (0.109, 0, -0.455)], 0.0048, B, 12))
    for x in (-0.115, 0.110): m.append(place(lathe("ball", [(0, 0.0062), (0.0045, 0.0045), (0.0063, 0), (0.0045, -0.0045), (0, -0.0062)][::-1], B, segments=14), (x, 0, -0.455), (1, 0, 0)))
    for x in XS:
        m.append(place(lathe("holder", [(0, z0 + 0.0315), (0.0075, z0 + 0.0315), (0.0075, z0 + 0.044), (0.0215, z0 + 0.0445), (0.0238, z0 + 0.0465), (0.0238, z0 + 0.0720), (0.0275, z0 + 0.0730), (0.0275, z0 + 0.0755), (0.0215, z0 + 0.0790), (0.0208, z0 + 0.0805), (0.0208, z0 + 0.1130), (0.0196, z0 + 0.1150), (0.0150, z0 + 0.1150), (0.0145, z0 + 0.1100), (0, z0 + 0.1100)], B, segments=36), (x, 0, 0)))
    fuse("frame", m); a = z0 + 0.0756; top = -0.500; g = []; e = []; f = []; s = []
    for k, x in enumerate(XS):
        g.append(place(lathe("cylinder", [(0.0222, a), (0.0500, a), (0.0522, a + 0.0022), (0.0525, a + 0.0045), (0.0525, top - 0.0012), (0.0512, top), (0.0498, top - 0.0012), (0.0498, a + 0.0060), (0.0482, a + 0.0034), (0.0222, a + 0.0030), (0.0222, a)], "glass-clear", segments=48, role="glass"), (x, 0, 0)))
        b = z0 + 0.1150; e.append(place(lathe("envelope", [(0.0128, b - 0.004), (0.0132, b + 0.004)] + smooth_line([(0.0140, b + 0.010), (0.0190, b + 0.028), (0.0255, b + 0.046), (0.0288, b + 0.060), (0.0262, b + 0.073), (0.0165, b + 0.083), (0.0060, b + 0.0872)], 16) + [(0.0022, b + 0.0890), (0, b + 0.0915)], "glass-clear", segments=32, role="glass"), (x, 0, 0)))
        s.append(place(lathe("cap", [(0.0133, b - 0.006), (0.0133, b + 0.0045), (0.0118, b + 0.0055), (0.0060, b + 0.0060), (0.0042, b + 0.0140), (0.0022, b + 0.0190), (0.0020, b + 0.0560), (0, b + 0.0580)], "metal-brass", segments=16, role="dynamic"), (x, 0, 0)))
        for j in range(5): q = 2 * math.pi * j / 5 + k * 0.4; c, d = math.cos(q), math.sin(q); f.append(rod("filament", [(x + 0.0046 * c, 0.0046 * d, b + 0.0195), (x + 0.0092 * c, 0.0092 * d, b + 0.0540)], 0.0011, "bulb-warm", 6, role="light"))
    fuse("glass", g); fuse("bulb-glass", e); fuse("bulb-stems", s); o = fuse("bulbs", f); o["role"] = "light"
