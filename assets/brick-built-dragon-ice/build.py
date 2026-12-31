"""The black and icy blue dragon behind the ship."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit(); k.M = Matrix.Scale(0.8, 4)
    dragon(k, "ink", "azure", "dark-gray", "sky", "white", spread=125, lift=58, tail=-1)
    center([k.done()])
