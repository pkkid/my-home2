"""Black floating shelf, 30 cm."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.flat_shelf(.30, .12, .035, "wood-black-brown-foil")
