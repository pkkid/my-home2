"""Four loose field stones for the bed around the mailbox."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/yard-kit"))
from yard import *


def build(): stones([(.30, -.28, .02), (.22, .10, -.14), (.17, .02, .20), (.13, .33, .06)], 31)
