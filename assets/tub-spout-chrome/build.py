"""Short chrome tub spout that swells and turns down at its end, with a pull knob for the shower on top. Wall at y=0.07, z=0 is the underside of its mouth."""
from bl.common import *
from bathkit import *

C = "metal-chrome-polished"


def build():
    L = [(0.0005, 0.043, 0.0300, 0.0300), (-0.0020, 0.043, 0.0302, 0.0302), (-0.0045, 0.043, 0.0290, 0.0290), (-0.0070, 0.0432, 0.0262, 0.0262), (-0.030, 0.0440, 0.0252, 0.0252), (-0.060, 0.0445, 0.0250, 0.0246), (-0.085, 0.0435, 0.0250, 0.0240), (-0.103, 0.0400, 0.0250, 0.0234), (-0.1155, 0.0330, 0.0248, 0.0224), (-0.1215, 0.0230, 0.0240, 0.0212), (-0.1230, 0.0120, 0.0232, 0.0200), (-0.1230, 0.0030, 0.0225, 0.0190), (-0.1230, 0.0000, 0.0215, 0.0180)]
    path = [(0, y, z) for y, z, _, _ in L]; body = sweep("body", path, [oval(a, b, 28, p=2.3) for _, _, a, b in L], C, caps=(False, False), angle=60); hole = stack("hole", [(oval(0.0216, 0.0181, 28, 0, -0.1230, p=2.3), 0.0012), (oval(0.0195, 0.0160, 28, 0, -0.1230, p=2.3), 0.0010)], "rubber-black", first=True, last=True, role="dynamic")
    pull = turned("pull", [(0.0042, -0.004), (0.0042, 0.0045), (0.0078, 0.0062), (0.0085, 0.0085), (0.0080, 0.0112), (0.0055, 0.0126), (0, 0.0130)], C, segments=20, at=(0, -0.104, 0.0610)); fuse("spout", [body, hole], "dynamic"); pull.name = "diverter"; pivot(pull, (0, -0.104, 0.061))
    shift(y=0.070)
