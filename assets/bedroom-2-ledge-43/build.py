"""Dark walnut ledge with a low lip, 43 cm."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.ledge(0.43, .12)
