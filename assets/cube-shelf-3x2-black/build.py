"""Low cube shelf with six open compartments."""
from cubes import *


def build():
    parts, _ = unit(3, 2, (1.12, 0.39, 0.77)); fuse("shelf", parts)
