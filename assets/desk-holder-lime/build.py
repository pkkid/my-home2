"""Lime green plastic holder with a slanted opening: high at the back, low in front."""
from famkit import *


def build():
    o = round_box("holder", 0.082, 0.062, 0.100, 0.010, 0.0026, BRICK, floor=0.004, flare=0.004, corner=6, steps=6)
    for v in o.data.vertices: k = v.co.z / 0.100; v.co.z -= 0.046 * k ** 1.5 * max(0, min(1, 0.5 - v.co.y / 0.070)) ** 1.0
    paint(o, "lime"); smooth(o, 40); center([o])
