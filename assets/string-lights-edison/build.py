"""Long side of the string of clear bulbs around the gazebo: 3.14 m with 4 bulbs."""
from bl.common import *
from strings import run


def build(): run(3.14, 4, seed=3)
