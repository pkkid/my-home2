"""White dresser mirror with a soft arch."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.arched_mirror(.86, .05, 1.06)
