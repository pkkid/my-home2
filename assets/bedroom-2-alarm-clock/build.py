"""Twin bell alarm clock in polished steel."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.alarm_clock()
