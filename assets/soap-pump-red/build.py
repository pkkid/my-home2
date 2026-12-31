"""Hand soap in a red glass bottle with a red pump and an invented label."""
from bl.common import *
from bathkit import *

from pump import *


def build():
    R = 0.0270; b = turned("glass", [(0, 0.0015), (0.0200, 0.0012), (0.0240, 0), (0.0262, 0.0016), (R, 0.0060), (R, 0.0900), (0.0262, 0.1000), (0.0232, 0.1090), (0.0180, 0.1165), (0.0140, 0.1205), (0.0128, 0.1235), (0.0128, 0.1300)], "glass-soap-red", segments=40, angle=60)
    fuse("bottle", [b, tag("label", 0, 0.018, 0.082, 0.0205, R, "label-soap-red")], "dynamic"); pump(0.1355, "plastic-red-gloss", turn=-25, reach=0.032)
