"""Makeup mirror with round bulbs, unlit."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.bulb_mirror()
