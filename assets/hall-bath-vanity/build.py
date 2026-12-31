"""Built-in maple vanity from wall to wall with a pale stone top and an undermount basin. The top runs into the slanted corner of the room."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.oak_vanity()
