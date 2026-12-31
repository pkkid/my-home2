"""Level pipe cover, 1.8 m, with a black boot at its left end where it meets the corner of the walls. The back is at y=0, the origin in the middle."""
from bl.common import *
from cover import *


def build():
    fuse("cover", [channel("run", [(-0.8995, 0), (0.900, 0)]), boot((-0.845, 0), (-1, 0)), sleeve((0.05, 0), (0.115, 0)), sleeve((0.855, 0), (0.900, 0))])
