"""Dark wood wall shelf with a black steel rail around it and a thin towel bar below. Back at y=0.07, z=0 is the underside of the bar."""
from bl.common import *
from bathkit import *

from railshelf import shelf


def build(): shelf(0.0430, bar=True, seed=4)
