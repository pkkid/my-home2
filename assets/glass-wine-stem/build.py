"""A plain thin wine glass, built upside down because it hangs by its foot in the rack: rim at height 0, foot on top."""
from bl.common import *
from tablekit import *


def build():
    out = smooth_line([(0.0330, 0.0006), (0.0372, 0.028), (0.0398, 0.056), (0.0372, 0.080), (0.0265, 0.098), (0.0120, 0.1075), (0.0052, 0.1145)], 20) + [(0.0037, 0.124), (0.0034, 0.150), (0.0036, 0.180), (0.0052, 0.1935), (0.0110, 0.1985), (0.0240, 0.2010), (0.0345, 0.2022), (0.0352, 0.2030), (0.0345, 0.2040), (0.0200, 0.2048), (0, 0.2050)]
    ins = smooth_line([(0, 0.1060), (0.0110, 0.1035), (0.0250, 0.0955), (0.0358, 0.0785), (0.0386, 0.056), (0.0361, 0.028), (0.0320, 0.0006)], 18) + [(0.0325, 0.0)]
    o = lathe("glass", ins + out, "glass-clear", segments=40, role="glass"); smooth(o, 60)
