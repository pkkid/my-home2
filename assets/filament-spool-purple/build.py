"""A spool of purple printing filament, lying flat."""
from bl.common import *
from spool import *


def build():
    end = [(0.0905 * math.cos(a), 0.0905 * math.sin(a), 0.030 + 0.012 * i / 10) for i, a in enumerate(-1.9 + 0.09 * i for i in range(11))] + [(0.0935 * math.cos(-0.93), 0.0935 * math.sin(-0.93), 0.052), (0.0955 * math.cos(-0.90), 0.0955 * math.sin(-0.90), 0.0635)]
    fuse("spool", spool("filament-purple") + [rod("end", end, 0.0009, "filament-purple", segments=6)])
