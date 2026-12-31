"""White climate control with a dark display. The parts are in assets/kit/vents.py. Wall at y=0."""
from bl.common import *
from vents import *


def build():
    white_control(0.12, 0.12, 0.0192, (0, 0.0205, 0.042, 0.0190), [(-0.036, -0.0160, 0.0060, 0.0036, 1), (-0.036, -0.0330, 0.0060, 0.0036, 1), (0.0, -0.0240, 0.0070, 0.0040, 1), (0.034, -0.0150, 0.0100, 0.0036, 1), (0.036, -0.0320, 0.0060, 0.0044, 2)])
