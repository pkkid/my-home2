"""Garden tools on a rail with a small shelf."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from yard import *


def build(): tool_wall()
