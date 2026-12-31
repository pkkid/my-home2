"""Printed cloth with a cartoon town, pinned to the wall."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.wall_cloth("art-bedroom-2-tapestry", 1.12, 1.12)
