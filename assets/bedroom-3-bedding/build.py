"""White quilt, pink plush blanket, satin pillows and sherpa cushions."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.bedding_three()
