"""White floating shelf, 57 cm."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.flat_shelf(.57, .11, .028, k.W1)
