"""Black folding treadmill, folded up."""
from lowerkit import *


def build():
    """The deck stands upright in front of the posts with its underside to the front, the handles reach forward."""
    K, G, S = "metal-black-powder", "plastic-black-satin", "metal-paint-gray"; p = []
    for s in (-1, 1):
        x = s * 0.34; p.append(tube_of([(x, -0.44, 0.030), (x, 0.42, 0.030)], 0.026)); p += [rod("cap", [(x, y - 0.012, 0.030), (x, y + 0.012, 0.030)], 0.030, "rubber-black", segments=16, role="shell") for y in (-0.43, 0.43)]
        p.append(steel([(x, 0.16, 0.040), (x, 0.345, 1.12)], 0.035, 0.065)); p.append(tube_of([(x, 0.355, 1.06), (x, 0.30, 1.15), (x, 0.05, 1.10), (x, -0.23, 0.93)], 0.017, bendr=0.07)); p.append(rod("grip", [(x, -0.03, 1.050), (x, -0.235, 0.927)], 0.0215, "rubber-black", segments=14, role="shell"))
        p.append(rod("pivot", [(s * 0.295, 0.175, 0.16), (s * 0.365, 0.175, 0.16)], 0.018, "metal-chrome-brushed", segments=14)); p.append(turned("wheel", [(0, -0.013), (0.030, -0.013), (0.034, -0.009), (0.034, 0.009), (0.030, 0.013), (0, 0.013)], "rubber-black", segments=24)); place(p[-1], (s * 0.385 if False else s * 0.300, 0.465, 0.036), (1, 0, 0))
    p += [rod("cross", [(-0.34, y, 0.030), (0.34, y, 0.030)], 0.020, K, segments=12, role="shell") for y in (0.40, 0.10)]; fuse("frame", p); d = []; lean = math.radians(5)
    def up(o): o.data.transform(Matrix.Translation((0, 0.115, 0.115)) @ Matrix.Rotation(-lean, 4, "X")); o.data.update(); return o
    d.append(up(box("belt", (-0.215, 0.020, 0.05), (0.215, 0.030, 1.17), "rubber-mat-black", 0.003))); d.append(up(box("bed", (-0.235, 0.000, 0.06), (0.235, 0.0195, 1.15), "enamel-black-cabinet", 0.002)))
    for s in (-1, 1): d.append(up(box("side", (s * 0.236, -0.030, 0.03), (s * 0.290, 0.034, 1.19), G, 0.008))); d.append(up(steel([(s * 0.18, -0.022, 0.06), (s * 0.18, -0.022, 1.13)], 0.03, 0.04, K)))
    for z in (0.18, 0.62, 1.08): d.append(up(steel([(-0.236, -0.018, z), (0.236, -0.018, z)], 0.03, 0.034, K, across=(0, 0, 1))))
    d += [up(rod("roller", [(-0.225, 0.004, z), (0.225, 0.004, z)], 0.026, "metal-chrome-brushed", segments=18, role="shell")) for z in (0.045, 1.175)]; d.append(up(prism("hood", [(0, 0.285, 0.050, 0.02), (0.13, 0.285, 0.050, 0.02), (0.15, 0.27, 0.035, 0.02)], G, corner=4, center=(0, -0.03)))); fuse("deck", d); c = []
    c.append(loft("console", [[(x, 0.300 + y, 1.115 + z) for y, z in ((0.10, 0.0), (0.105, 0.09), (0.075, 0.205), (0.050, 0.215), (-0.075, 0.075), (-0.075, 0.040))] for x in (-0.36, -0.355, 0.355, 0.36)], G, angle=25)); c.append(ribbon("panel", [(0, 0.236, 1.206), (0, 0.332, 1.314)], 0.40, 0.003, "plastic-graphite")); c.append(ribbon("lcd", [(0, 0.281, 1.2615), (0, 0.320, 1.3055)], 0.22, 0.003, "display-black-glass", role="dynamic"))
    c.append(rod("key", [(0, 0.2495, 1.2235), (0, 0.2475, 1.2255)], 0.016, "plastic-red-gloss", segments=20)); fuse("console", c)
    for o in bpy.data.objects: o.data.transform(Matrix.Translation((0, -0.029, 0)))
