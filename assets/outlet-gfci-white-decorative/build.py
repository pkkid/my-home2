"""Safety outlet in a plate with crown molding. The parts are in assets/kit/plates.py. Wall at y=0."""
from bl.common import *
from plates import *


def build():
    fuse("outlet", crown(0.0350, [(0, 0, *OPEN)]) + gfci(buttons=(WHITE, WHITE)) + plate_screws(0, seed=4, z=0.0420))
