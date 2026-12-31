"""Low dark roof vent: a flat flashing sheet with a square hood that slopes toward the lower side (-Y), and a dark slot under its edge. The base is flat: tilt it with the roof."""
from bl.common import *
from porchkit import *


def build():
    m = "metal-black-powder"; p = [prism("flashing", [(-0.002, 0.225, 0.225, 0.008), (0.0012, 0.225, 0.225, 0.008), (0.0020, 0.2242, 0.2242, 0.008)], m)]
    p.append(prism("throat", [(0.0015, 0.130, 0.130, 0.006), (0.050, 0.130, 0.130, 0.006)], "plastic-black-matte", center=(0, 0.010)))
    def ring(hw, y0, y1, z0, z1, r): return [(x, (y0 + y1) / 2 + y, z0 + (z1 - z0) * ((y + (y1 - y0) / 2) / (y1 - y0))) for x, y in outline(hw, (y1 - y0) / 2, r, 4)]
    p.append(loft_("hood", [ring(0.158, -0.170, 0.172, 0.0300, 0.0300, 0.012), ring(0.166, -0.180, 0.180, 0.0290, 0.0290, 0.014), ring(0.167, -0.181, 0.181, 0.0305, 0.0305, 0.014), ring(0.166, -0.180, 0.180, 0.0480, 0.0720, 0.014), ring(0.160, -0.174, 0.174, 0.0560, 0.0840, 0.016), ring(0.145, -0.158, 0.158, 0.0610, 0.0920, 0.018), ring(0.060, -0.070, 0.070, 0.0780, 0.0975, 0.015)], m, angle=35, cap=True)); p.append(prism("under", [(0.0290, 0.157, 0.171, 0.012), (0.0300, 0.157, 0.171, 0.012)], "plastic-black-matte"))
    for s in (-1, 1):
        for y in (-0.17, 0.0, 0.17): p += screw((s * 0.205, y, 0.0019), (0, 0, 1), 0.0050, "steel-galvanized", role="shell")
        p.append(box("leg", (min(s * 0.133, s * 0.150), -0.120, 0.0018), (max(s * 0.133, s * 0.150), 0.130, 0.0305), m, 0.001))
    fuse("vent", p)
