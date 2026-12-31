"""The gray armored suit in front of the panda, with a cannon on its shoulder and red lights in its hands."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit()
    mech(k, 150, "ink", "dark-gray", "gray", joint="black", stance=30, bulk=1.2, arms=((-78, -16, 104), (78, -12, 126)), face="silver", feet=1.1, chest="red", hands="gray")
    k.rod((66, 10, 150), (16, 14, 134), 7, "dark-gray", 16); k.rod((65, 10, 149.6), (74, 9.3, 152.5), 8, "red", 16); k.rod((9, 14.6, 131.8), (17, 14, 134.3), 8, "red", 16); k.box(28, 36, 8, 18, 110, 140, "black")
    for s, x, y, z in ((-1, -63, -21, 78), (1, 63, -18, 95)): k.rod((x, y, z), (x + s * 1, y - 5, z), 3.6, "red", 12)
    center([k.done()])
