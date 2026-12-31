"""White oval undermount basin: an even bowl that runs down to a bronze pop-up drain. The rim touches the underside of the counter."""
from bl.common import *
from bathkit import *
from drain import popup

TOP = 0.137; N = 56                                         # 3 mm of the place in the layout reach into the stone, so the rim ends below it


def build():
    R = [(oval(0.200, 0.145, N), TOP - 0.012), (oval(0.200, 0.145, N), TOP - 0.0004), (oval(0.1925, 0.1375, N), TOP - 0.0004), (oval(0.1922, 0.1372, N), TOP - 0.004)]
    for k, z in ((0.985, 0.118), (0.955, 0.098), (0.905, 0.078), (0.835, 0.060), (0.745, 0.0455), (0.635, 0.0350), (0.510, 0.0280), (0.385, 0.0238), (0.265, 0.0210)): R.append((oval(0.1922 * k, 0.1372 * k + 0.004 * (1 - k), N), z))
    c = oval(0.0215, 0.0215, N); last = R[-1][0]
    for k, z in ((0.45, 0.0194), (0.85, 0.0180), (1.0, 0.0168)): R.append((blend(last, c, k), z))
    o = loft("basin", [lay(p, z) for p, z in R], "porcelain-white", angle=80)
    if sum(p.normal.z * p.area for p in o.data.polygons if p.center.z < 0.06) < 0: o.data.flip_normals()
    spill = turned("overflow", [(0.0, 0.0012), (0.0060, 0.0010), (0.0066, 0.0016), (0.0098, 0.0016), (0.0104, 0.0004), (0.0104, -0.002)], "metal-bronze-copper", segments=24, at=(0, 0.1350, 0.1040), toward=(0, -0.97, 0.24)); popup("drain", (0, 0, 0.0172), "metal-bronze-copper"); spill["role"] = "dynamic"
    base = turned("foot", [(0.0, 0.0), (0.017, 0.0), (0.017, 0.012)], "metal-bronze-dark", segments=16); base["role"] = "dynamic"
