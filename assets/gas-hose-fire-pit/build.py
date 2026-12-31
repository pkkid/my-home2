"""Black gas hose with brass nuts between the fire table and the box with its bottle. Runs along X; the origin is the middle, at the height of the fittings."""
from bl.common import *
from porchkit import *


def build():
    p = [rod("hose", bend([(-0.040, 0, 0), (-0.026, 0, 0.000), (-0.008, 0.002, -0.013), (0.008, 0.002, -0.013), (0.026, 0, 0.0), (0.040, 0, 0)], 6), 0.0065, "rubber-black", 14)]
    for s in (-1, 1): p += [place(turned("nut", [(0.0072, 0.0), (0.0105, 0.0004), (0.0110, 0.0012), (0.0110, 0.0100), (0.0104, 0.0110), (0, 0.0110)], "metal-brass-satin", 6), (s * 0.0385, 0, 0), (s, 0, 0)), place(turned("sleeve", [(0.0066, 0), (0.0080, 0.0006), (0.0080, 0.0130), (0.0068, 0.0136)], "steel-brushed", 20), (s * 0.0250, 0, 0), (s, 0, 0))]
    fuse("hose", p)
