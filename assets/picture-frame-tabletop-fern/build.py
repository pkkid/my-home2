"""Thin walnut frame with a pressed fern. The real pictures show people, so these are neutral."""
import types
from bl.common import material
import famkit
from famkit import *


def build():
    famkit.load = lambda path: types.SimpleNamespace(PRINTS={"cliff": (0, 0, 0, 0.150, 0.190, 0.005, 0.005), "mist": (0, 0, 0, 0.170, 0.120, 0.165, 0.005), "fern": (0, 0, 0, 0.130, 0.180, 0.345, 0.005)}, SHEET=(0.48, 0.20))
    o = frame((0.16, 0.21), 0.012, "fern", body="wood-walnut-warm", depth=0.013, lean=5.0)
    for i, m in enumerate(o.data.materials):
        if m.name.startswith("print-small-landscapes"): o.data.materials[i] = material("print-small-landscapes-2")
