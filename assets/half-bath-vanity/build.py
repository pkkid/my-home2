"""Built-in maple vanity with two doors, a pale stone top from wall to wall, and an undermount basin."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.oak_vanity_small()
