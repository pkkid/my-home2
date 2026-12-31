"""The windows of the rec room stand far out in the thick wall. Pine boards line the niche, and its bottom is a seat."""
from winkit import *


def build():
    h = hung_window("rec-window", None, y=0.080, trim=False); to = 0.066
    pine_lining(h, to, bottom=False, seed=20); pine_casing(h, seed=30); n = 3; d = (to + h.half + 0.030) / n
    join("seat-pine", [board("s", (h.x0 - 0.098 - 0.012 if k == 0 else h.x0 + 0.0, -h.half - 0.030 + d * k + 0.0003, h.z0 - 0.012), (h.x1 + 0.098 + 0.012 if k == 0 else h.x1, -h.half - 0.030 + d * (k + 1) - 0.0003, h.z0 + 0.010), "x", 41 + k) for k in range(n)]); finish()
