"""Dark wood frame with a thin inner step and a picture of a misty mountain lake, drawn for this project."""
import types
from bl.common import material
import famkit
from famkit import *


def build():
    famkit.load = lambda path: types.SimpleNamespace(PRINTS={"lake": (0, 0, 0, 0.180, 0.130, 0, 0)}, SHEET=(0.180, 0.130))
    o = frame((0.250, 0.200), 0.020, "lake", mat=0.0155, body="wood-black-brown-foil", depth=0.018, lean=8.0, lip=0.005)
    for i, m in enumerate(o.data.materials):
        if m.name.startswith("print-small-landscapes"): o.data.materials[i] = material("print-misty-lake")
