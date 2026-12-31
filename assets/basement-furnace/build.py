"""Furnace in dark sheet metal with its plenum, a return duct beside it, and a filter slot."""
from lowerkit import *
from cellarkit import pipe, drum


def build():
    G, D = "steel-galvanized", "enamel-gray-textured"; p = [box("case", (-0.53, -0.36, 0.02), (0.05, 0.38, 1.12), D, 0.006), box("door", (-0.505, -0.372, 0.10), (0.025, -0.358, 0.56), D, 0.006), box("door", (-0.505, -0.372, 0.58), (0.025, -0.358, 1.09), D, 0.006)]
    p += [box("vent", (-0.40, -0.3745, 0.92 + 0.022 * i), (-0.08, -0.3715, 0.930 + 0.022 * i), "plastic-black-matte", 0, role="dynamic") for i in range(6)] + [box("f", (-0.53, -0.36, 0), (0.05, 0.38, 0.021), "plastic-black-matte", 0)]; fuse("furnace", p)
    q = [box("plenum", (-0.51, -0.33, 1.12), (0.03, 0.35, 2.36), G, 0.003), box("return", (0.13, -0.30, 0.0), (0.53, 0.34, 2.36), G, 0.003), box("boot", (0.05, -0.28, 0.06), (0.135, 0.32, 0.50), G, 0.002)]
    for z in (1.45, 1.92): q.append(box("seam", (-0.514, -0.334, z), (0.034, 0.354, z + 0.024), G, 0.002))
    for z in (0.62, 1.24, 1.86): q.append(box("seam", (0.126, -0.304, z), (0.534, 0.344, z + 0.024), G, 0.002))
    fuse("ducts", q); e = [box("switch", (0.055, -0.33, 1.02), (0.11, -0.25, 1.13), G, 0.003, role="dynamic"), pipe([(0.08, -0.29, 1.13), (0.08, -0.29, 2.36)], 0.008, G, 8), pipe([(-0.56 + 0.05, -0.20, 0.70), (-0.545, -0.20, 0.70), (-0.545, -0.20, 2.36)], 0.012, "metal-black", 10)]; fuse("small", e)
