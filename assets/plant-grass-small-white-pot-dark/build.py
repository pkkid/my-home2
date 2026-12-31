"""Small artificial plant with broader, darker blades, in the same square white pot."""
from bl.common import *
from bathkit import *

from grass import *


def build(): pot(); sprigs(8, 54, 0.082, 8, 0.034, 0.0080, "leaf-faux-dark", 0.056, droop=0.4, spread=0.52)
