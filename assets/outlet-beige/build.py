"""Beige wall plate with a phone jack. The parts are in assets/kit/plates.py. Wall at y=0."""
from bl.common import *
from plates import *


def build():
    B = "plastic-beige"; parts = [plate(1, [(0, 0, 0.0076, 0.0082)], B), box("well", (-0.0076, -0.0016, -0.0082), (0.0076, -0.0007, 0.0082), DARK, 0), *plate_screws(0, B, 2, 0.0300)]
    j = extrude("jack", outline(0.0074, 0.0080, 0.0008, 2), 0.0048, B, "y", -0.0060, 0.0003); j = pierce(j, [(0, 0.0004, 0.0052, 0.0040), (0, -0.0042, 0.0026, 0.0014)]); parts += [j]
    parts += [box("wire", (x - 0.00022, -0.0042, -0.0030), (x + 0.00022, -0.0016, 0.0030), "metal-brass", 0) for x in (-0.0024, -0.0008, 0.0008, 0.0024)]; fuse("plate", parts)
