"""White thermostat with a dark display. The parts are in assets/kit/vents.py. Wall at y=0."""
from bl.common import *
from vents import *


def build():
    white_control(0.12, 0.11, 0.0192, (0, 0.0135, 0.041, 0.0215), [(-0.034, -0.0265, 0.009, 0.0045, 1), (0, -0.0265, 0.009, 0.0045, 1), (0.034, -0.0265, 0.009, 0.0045, 1)])
