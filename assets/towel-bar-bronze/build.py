"""Oil-rubbed bronze towel bar, 0.68 m, on trumpet posts, with a folded beige terry towel. The bar runs along x at y=0; the wall is at y=0.04."""
from bl.common import *
from bathkit import *

from bell import rail; from bars import hung


def build(): fuse("bar", rail(0.68, 0.040, 0.025, "metal-bronze-dark")); hung("towel", "towel-terry-beige", "towel-hem-beige", width=0.330, front=0.400, back=0.360, bar=(0.050, 0, 0.025), seed=9, r=0.0082, layers=2, thick=0.0052)
