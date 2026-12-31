"""Small artificial plant with fine light green needles, in a square white pot."""
from bl.common import *
from bathkit import *

from grass import *


def build(): pot(); sprigs(3, 78, 0.092, 14, 0.0180, 0.0034, "leaf-faux-light", 0.056, spread=0.56)
