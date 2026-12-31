"""A drawer that really pulls out: a thin box behind a front, with a few tidy things in it. Shared by the office drawers and the craft room desk."""
import sys
from bl.common import ROOT, box
from famkit import *


def tray(w, d, h, y, z, mat, floor="wood-black-brown-foil"):
    """The box: w wide, d deep behind y, h high, standing on z. Returns its parts."""
    t = 0.010; K = dict(role="dynamic"); B = lambda n, a, b, m=mat: box(n, a, b, m, 0.0008, **K)
    return [B("side", (s * w / 2, y, z), (s * (w / 2 - t), y + d, z + h)) for s in (-1, 1)] + [B("rear", (-w / 2 + t, y + d - t, z), (w / 2 - t, y + d, z + h * 0.92)), B("fore", (-w / 2 + t, y, z), (w / 2 - t, y + t, z + h * 0.92)), B("floor", (-w / 2 + t, y + t, z + 0.004), (w / 2 - t, y + d - t, z + 0.009), floor)]


def lay(o, at, turn):
    o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")); o.data.update(); return o


def things(at, mirror=1):
    """A closed notebook, a ruler, and two pencils, squared up. at: the middle of the floor of the drawer."""
    x, y, z = at; m = mirror; q = [lay(pbox((-0.052, -0.074, 0), (0.052, 0.074, 0.009), "navy", 0.0015), (x + m * 0.045, y + 0.035, z), 2)]
    q.append(lay(box("ruler", (-0.013, -0.100, 0), (0.013, 0.100, 0.0022), "steel-brushed", 0.0004, role="dynamic"), (x - m * 0.045, y + 0.020, z), -1))
    for k in (0, 1): p = pencil((0, -0.085, 0.0037), (0, 0.075, 0.0037), ("yellow", "green")[k]); q += [lay(o, (x - m * (0.078 + 0.014 * k), y + 0.012 * k, z), 1.5 - 4 * k) for o in p]
    return q
