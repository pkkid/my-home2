"""The black walking machine in front of the ship."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit()
    mech(k, 205, "black", "ink", "dark-gray", joint="dark-gray", stance=27, bulk=1.12, arms=((-50, -22, 92), (54, -14, 86)), face="black", feet=1.15, chest="steel")
    for s in (-1, 1): k.rod((s * 42, -26, 172), (s * 42, 26, 172), 9, "ink", 16); k.rod((s * 42, -28, 172), (s * 42, -24, 172), 6, "dark-gray", 14); k.limb((s * 16, -16, 112), (s * 30, -20, 84), [(0, 5, 5), (0.5, 5, 5), (1, 5, 5)], "dark-gray", 2)
    center([k.done()])
