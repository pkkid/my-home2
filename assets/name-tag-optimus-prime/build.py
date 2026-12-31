"""The name tag at the feet of the truck robot. The owner asked for the name."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build(): k = Kit(); k.sign(0, 0, 0, 62, 36, name="OPTIMUS PRIME"); center([k.done()])
