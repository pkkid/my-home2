"""The name tag at the feet of the giant armored suit, with its toy person. The owner asked for the name."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit(); k.sign(-18, 0, 0, 66, 34, name="HULKBUSTER"); k.box(22, 50, -6, 14, 0, 3, "ink"); k.person(36, 4, 3, 0, shirt="wine", legs="black", hair="black"); center([k.done()])
