"""Marble corner shelf, a quarter round with a soft front edge. Its corner is at the back left (-x, +y)."""
from bl.common import *
from bathkit import *

def build():
    s = 0.21; q = [(-s / 2, s / 2), (-s / 2, -s / 2), (-s / 2 + 0.030, -s / 2)] + [(-s / 2 + 0.030 + (s - 0.030) * math.sin(a), s / 2 - 0.030 - (s - 0.030) * math.cos(a)) for a in (math.pi / 2 * i / 14 for i in range(1, 15))] + [(s / 2, s / 2)]
    e = lambda i: inset(q, i); o = stack("shelf", [(e(0.004), 0), (e(0.0012), 0.0012), (e(0), 0.004), (e(0), 0.016), (e(0.0012), 0.0188), (e(0.004), 0.020)], "marble-white-gray", flat=True, angle=50, role="dynamic"); world_uv(o)
