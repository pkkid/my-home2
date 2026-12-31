"""White closet shelf with a chrome rod, 1.53 m wide."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.rod_shelf(1.53)
