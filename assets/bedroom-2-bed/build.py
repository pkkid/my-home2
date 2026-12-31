"""Queen bed in dark gray cloth with a shelf in the headboard."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.gray_bed()
