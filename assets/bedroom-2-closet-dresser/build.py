"""Oak dresser with seven drawers and dark drop handles."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.chest(1.24, .45, .80, [(.28, [1 / 3] * 3), (.36, [.5, .5]), (.36, [.5, .5])], "wood-oak-brown", k.cup, feet=.06, seed=5, two=1)
