"""32 inch TV on a wall bracket with a small shelf, screen off."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.wall_tv()
