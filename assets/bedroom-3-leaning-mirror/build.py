"""Tall white framed mirror, leaning back."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.framed_mirror(.35, 1.22, .030, k.W1, on_wall=False, tilt=6)
