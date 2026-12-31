"""The same sheer curtain for the right side of the window: its straight edge is on the right."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/curtain-sheer-white-leaf"))
from sheer import panel


def build(): panel(side=-1, seed=7, file="surface-right.npz")
