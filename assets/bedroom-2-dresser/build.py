"""Walnut chest of four drawers with reeded edges and brass pulls."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.chest(.92, .47, 1.09, [(.25, [1])] * 4, "wood-walnut-warm", k.bail, feet=.06, reeds=True, seed=2, two=1.5)
