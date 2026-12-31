"""Attic hatch, stained plywood in a white casing. The parts are in assets/kit/vents.py. Ceiling at z=0."""
from bl.common import *
from vents import *


def build():
    hatch(0.83, 0.62, "wood-chestnut-dark", trim=0.060, thick=0.026, wood=True)
