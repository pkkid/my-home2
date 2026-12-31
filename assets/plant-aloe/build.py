"""A small spotted aloe in a white pot with rings around it."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-white", 0.040, 0.054, 0.110, ripple=9, segments=36); soil(0.097, 0.049, 4); B = Green(); aloe(B, 0.098, 0.048, 27, 0.118, 3); B.done("leaves", "leaf-aloe")
