"""White attic hatch. The parts are in assets/kit/vents.py. Ceiling at z=0."""
from bl.common import *
from vents import *


def build():
    hatch(0.68, 1.29, PAINT, trim=0.045, thick=0.0125, pull=True)
