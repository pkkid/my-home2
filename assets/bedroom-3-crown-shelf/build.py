"""White shelf with a molded edge, 58 cm."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.crown_shelf(.58, .115)
