"""The small armored suit in red and gold on top of the white shelves, wide and stooped, one arm forward."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit()
    mech(k, 135, "dark-red", "dark-red", "yellow", joint="black", stance=27, bulk=1.42, arms=((-66, 4, 84), (74, -26, 88)), face="gold", feet=1.3, chest="light-blue", hands="gold")
    for s in (-1, 1): k.box(s * 26 - 9, s * 26 + 9, -20, 12, 100, 112, "dark-red"); k.box(s * 26 - 6, s * 26 + 6, -21, -18, 102, 109, "gold"); k.box(s * 18 - 5, s * 18 + 5, -13, -9, 46, 52, "gold")
    center([k.done()])
