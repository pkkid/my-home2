"""Narrow silver frame with a hill above the clouds. The real pictures show people, so these are neutral."""
import types
from bl.common import material
import famkit
from famkit import *


def build():
    famkit.load = lambda path: types.SimpleNamespace(PRINTS={"cliff": (0, 0, 0, 0.150, 0.190, 0.005, 0.005), "mist": (0, 0, 0, 0.170, 0.120, 0.165, 0.005), "fern": (0, 0, 0, 0.130, 0.180, 0.345, 0.005)}, SHEET=(0.48, 0.20))
    o = frame((0.18, 0.13), 0.009, "mist", body="metal-silver-satin", depth=0.010, lean=5.0)
    for i, m in enumerate(o.data.materials):
        if m.name.startswith("print-small-landscapes"): o.data.materials[i] = material("print-small-landscapes-2")
