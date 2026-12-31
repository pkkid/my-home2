"""Pine desk on a black steel frame with wire sides."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.pine_desk(.86, .46, .73)
