"""Bronze metal box for the gas bottle: the same panels as the fire table, and a lid with a hand hole near its front edge."""
from bl.common import *
from metalbox import *


def build():
    hw, hd, h = 0.20, 0.21, 0.58; p = body(hw - 0.007, hd - 0.007, 0.014, h - 0.020, back=0.005)
    def slot(a, b, z, cy=-0.125): return [(a * math.copysign(abs(math.cos(t)) ** 0.75, math.cos(t)), cy + b * math.sin(t), z) for t in (math.radians(-86.25 + 360 * k / 48) for k in range(48))]
    def rect(i, z, r):
        big = outline(hw - i, hd - i, r, 11); return [(x, y, z) for x, y in big]
    p.append(loft("lid", [rect(0, h - 0.026, 0.006), rect(0, h - 0.0024, 0.006), rect(0.0007, h - 0.0007, 0.0055), rect(0.0024, h, 0.005), slot(0.0565, 0.0190, h), slot(0.0550, 0.0175, h - 0.0008), slot(0.0545, 0.0170, h - 0.0025), slot(0.0545, 0.0170, h - 0.012), slot(0.0560, 0.0185, h - 0.012), rect(0.003, h - 0.012, 0.004), rect(0.003, h - 0.026, 0.004)], BRONZE, closed=True))
    p.append(box("inside", (-0.12, -0.18, h - 0.14), (0.12, 0.02, h - 0.136), "plastic-black-matte", 0)); q = p[-1]
    for a, b in (((-0.12, -0.18), (-0.118, 0.02)), ((0.118, -0.18), (0.12, 0.02)), ((-0.118, -0.18), (0.118, -0.178)), ((-0.118, 0.018), (0.118, 0.02))): p.append(box("inside", (*a, h - 0.136), (*b, h - 0.0125), "plastic-black-matte", 0))
    fuse("box", p)
