"""Shower curtain that opens to the wall end (-x). Hangs from the rod at y=0, 1.97 above its lower edge. The room is at -y, the two liners hang on the tub side."""
import sys
from bl.common import *
from bathkit import *

sys.path.insert(0, str(ROOT / "assets/shower-curtain-blue-ogee")); from curtain import curtain


def build(): curtain()
