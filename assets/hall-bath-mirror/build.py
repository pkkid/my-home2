"""Mirror in a pewter colored frame."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.framed_mirror(.66, .86, .055, "metal-pewter-dark")
