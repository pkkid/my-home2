"""Low black bookcase with three shelves."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.bookcase(.46, .28, 1.0, 3, "wood-black-brown-foil")
