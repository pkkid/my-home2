"""The same small marble corner shelf with raised backs, 8.5 cm. Its corner is at the back left (-x, +y)."""
from bl.common import *
from bathkit import *

from winged import winged


def build(): winged(0.085, 0.076, seed=1)
