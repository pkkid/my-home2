"""The slim dark red suit that stands behind the hut, arms out to the sides, on long thin legs."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit()
    mech(k, 222, "wine", "dark-red", "gold", joint="black", stance=20, bulk=0.86, arms=((-70, -8, 132), (70, -8, 132)), face="gold", feet=0.8, chest="light-blue")
    for s in (-1, 1): k.rod((s * 22, 0, 0), (s * 22, 0, 2.6), 17, "dark-gray", 22); k.limb((s * 24, 14, 168), (s * 40, 30, 196), [(0, 12, 6), (0.6, 14, 5), (1, 5, 3)], "dark-red", 1)
    center([k.done()])
