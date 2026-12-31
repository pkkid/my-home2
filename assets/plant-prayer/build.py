"""Prayer plant with its light and dark herringbone leaves, in a small white pot."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-white", 0.046, 0.060, 0.105, lip=(0.014, 0.003)); soil(0.092, 0.056, 6); B, S = Green(), Green(); prayer(B, S, 0.094, 0.052, 26, 0.076, 9, tall=0.125)
    B.done("leaves", "leaf-prayer"); S.done("stalks", "stem-green")
