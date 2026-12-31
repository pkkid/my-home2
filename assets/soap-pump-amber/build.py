"""Hand soap in a flat amber bottle with rounded shoulders, a white pump, and an invented label."""
from bl.common import *
from bathkit import *

from pump import *


def build():
    w, d = 0.066, 0.040; R = [(w - 0.008, d - 0.008, 0.0, 0.010), (w - 0.002, d - 0.002, 0.0008, 0.012), (w, d, 0.0035, 0.0130), (w, d, 0.1130, 0.0130), (w - 0.003, d - 0.0015, 0.1220, 0.0140), (w - 0.013, d - 0.005, 0.1300, 0.0150), (w - 0.027, d - 0.010, 0.1352, 0.0145), (0.0290, 0.0275, 0.1380, 0.0137), (0.0270, 0.0270, 0.1410, 0.0134), (0.0266, 0.0266, 0.1460, 0.0132)]
    b = stack("glass", [(rrect(x, y, r, 6), z) for x, y, z, r in R], "glass-soap-amber", role="dynamic", angle=45); fuse("bottle", [b, tag("label", -d / 2, 0.020, 0.104, 0.0200, 0, "label-soap-amber")], "dynamic"); pump(0.1530, "plastic-white", turn=20, reach=0.034, size=1.02)
