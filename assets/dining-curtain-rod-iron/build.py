"""Black iron rod with two ball ends on two brackets. The origin is on the wall, at the height of the rod."""
from shapes import *


def build():
    M, D = "metal-black-powder", -0.062; L = 0.372; p = [rod("rod", [(-L, D, 0), (L, D, 0)], 0.0095, M, 16, role="shell")]
    for s in (-1, 1):
        p.append(place(turned("ball", [(0, 0), (0.0125, 0), (0.0135, 0.003), (0.0105, 0.007), (0.0085, 0.010), (0.0145, 0.0145), (0.0185, 0.0215), (0.0185, 0.0275), (0.0140, 0.0345), (0, 0.0375)], M, 24), (s * L, D, 0), (s, 0, 0)))
        x = s * 0.330; p.append(bar("arm", [(x, 0, -0.022), (x, -0.030, -0.022), (x, D, -0.0135)], 0.014, 0.005, M, r=0.001, corner=1, ease=0)); p.append(bar("cup", [(x, D + 0.0125 * math.cos(a), 0.0125 * math.sin(a)) for a in (math.radians(d) for d in range(185, 361, 25))], 0.014, 0.0028, M, r=0.0008, corner=1, ease=0)); p.append(box("plate", (x - 0.011, -0.0035, -0.046), (x + 0.011, 0, 0.014), M, bevel=0.001))
    fuse("rod", p)
