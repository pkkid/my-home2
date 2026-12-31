"""Black runner mat: ribbed herringbone fiber on a rubber backing with a narrow flat rim."""
from bl.common import *
from hallkit import *


def build():
    w, d = 0.800, 0.300; rim = hoop("rim", [(0, 0), (0, 0.0012), (0.0022, 0.0038), (0.0110, 0.0048), (0.0140, 0.0046), (0.0140, 0.0)], w, d, 0.010, "rubber-black", 4)
    pile = prism("pile", [(0.0030, w - 0.0126, d - 0.0126, 0.004), (0.0078, w - 0.0126, d - 0.0126, 0.004), (0.0094, w - 0.0140, d - 0.0140, 0.004), (0.0100, w - 0.0175, d - 0.0175, 0.003)], "mat-herringbone-black", corner=3, angle=60); fuse("mat", [rim, pile])
