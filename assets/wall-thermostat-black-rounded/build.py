"""Smart thermostat, very round, blue digits. The parts are in assets/kit/vents.py. Wall at y=0."""
from bl.common import *
from vents import *


def build():
    dome_control(2.9, "display-thermostat-blue", 0.030)
