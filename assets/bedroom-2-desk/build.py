"""Small black desk on square steel legs."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.desk_black(1.04, .55, .75)
