"""Timber border of the play area with wood chips."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from yard import *


def build(): play_border()
