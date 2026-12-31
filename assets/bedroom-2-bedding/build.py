"""White comforter, blue plush blanket, two white pillows and a small spotted one."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.bedding_two()
