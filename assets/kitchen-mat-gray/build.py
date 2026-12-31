"""Soft anti-fatigue mat in front of the sink, dark gray, with beveled edges."""
from bl.common import *
from appliance import loft


def build():
    r = lambda d, z: (-0.60 + d, 0.60 - d, -0.24 + d, 0.24 - d, 0.022, z); o = loft("mat", [r(0, 0), r(0.0005, 0.003), r(0.014, 0.0145), r(0.018, 0.016), r(0.022, 0.0163)], "rubber-mat-black", plane="xy", k=5, angle=50); world_uv(o)
