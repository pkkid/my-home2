"""White nightstand with one drawer, an open shelf, and a glass top."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.chest(.46, .38, .62, [(1.0, [1])], k.W1, k.knob, feet=.10, framed=True, glass=True, apron=False, open_low=.42, stile=.036)
