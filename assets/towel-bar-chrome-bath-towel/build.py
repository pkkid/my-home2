"""Chrome towel bar, 0.62 m, with a folded beige bath towel. The bar runs along x at y=0; the wall is at y=0.04."""
from bl.common import *
from bathkit import *

from bars import *


def build(): bar(0.62, 0.040, 0.025, "metal-chrome-polished"); hung("towel", "towel-terry-beige", "towel-hem-beige", width=0.440, front=0.560, back=0.480, bar=(0.012, 0, 0.025), seed=9, r=0.0080, layers=2, thick=0.0055)
