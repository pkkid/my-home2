"""Smart thermostat, glossy black with white digits. The parts are in assets/kit/vents.py. Wall at y=0."""
from bl.common import *
from vents import *


def build():
    dome_control(4.6, "display-thermostat-white", 0.030)
