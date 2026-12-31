"""A plain black floating shelf with eased edges. Its bracket is hidden inside."""
from bl.common import *
from tablekit import *


def build():
    fuse("shelf", [board("shelf", (-0.235, -0.070, 0), (0.235, 0.070, 0.018), "paint-black-wood", "x", 3, bevel=0.0022)])
