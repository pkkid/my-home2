"""The red and yellow dragon beside the ship."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit()
    dragon(k, "red", "orange", "yellow", "yellow", "bone", spread=70, lift=26)
    center([k.done()])
