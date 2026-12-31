"""Level pipe cover that turns up at its left end, with sleeves over both joints and a black boot at the right end. The back is at y=0, the origin at the middle of the level part's right end."""
from bl.common import *
from cover import *


def build():
    r = 0.085; x = -0.500; bend_ = arc((x + r, r), r, 270, 180); fuse("cover", [channel("run", [(0, 0), (x + r, 0)] + bend_[1:] + [(x, 0.250)]), sleeve((x + r + 0.055, 0), (x + r + 0.005, 0)), sleeve((x, r + 0.005), (x, r + 0.055)), boot((-0.055, 0), (1, 0))])
