"""Garden shed door, right leaf."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from shed_parts import *


def build(): door(False)
