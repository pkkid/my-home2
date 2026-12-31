"""The panel beside the front door: brown like the door, with one narrow pane and white bars."""
from winkit import *


def build():
    h = Hole("front-sidelight-left"); t = 0.044; w, z0, z1 = 0.158, 0.300, 1.880
    d = leaf("panel", h.x0, h.x1, h.z0, h.z1, t, window=(-w / 2, z0, w / 2, z1), mat=BROWN, role="shell"); runs = grid(-w / 2 + 0.011, z0 + 0.011, w / 2 - 0.011, z1 - 0.011, 1, 5)
    join("bars", [strips("b", runs, t / 2, s, VINYL, 0.0075, 0.007) for s in (-1, 1)]).parent = d; d.location.y = -h.half; finish()
