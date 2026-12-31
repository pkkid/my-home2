"""Natural cotton hammock chair on a wooden bar, hung from the ceiling."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.hammock_chair()
