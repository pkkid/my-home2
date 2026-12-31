"""Short side of the string of clear bulbs around the gazebo: 2.50 m with 3 bulbs."""
from bl.common import *
from strings import run


def build(): run(2.50, 3, seed=8)
