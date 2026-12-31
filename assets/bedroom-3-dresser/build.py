"""White dresser with seven framed drawers, round knobs, and a glass top."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.chest(1.40, .46, .86, [(.27, [.25, .5, .25]), (.365, [.5, .5]), (.365, [.5, .5])], k.W1, k.knob, feet=.075, framed=True, glass=True)
