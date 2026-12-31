"""Timber edge of the planting strip along the garage."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from yard import *


def build(): strip_edging()
