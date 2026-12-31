"""Chrome towel bar, 0.49 m, with a beige ribbed hand towel. The bar runs along x at y=0; the wall is at y=0.04."""
from bl.common import *
from bathkit import *

from bars import *


def build(): bar(0.49, 0.040, 0.025, "metal-chrome-polished"); hung("towel", "towel-ribbed-beige", "towel-hem-beige", width=0.315, front=0.330, back=0.300, bar=(-0.045, 0, 0.025), seed=4, r=0.0080, layers=1, thick=0.0042)
