"""Yellow gaming mat with a little submarine, own design."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.desk_mat(.8, .34, "print-mat-yellow-sea")
