"""Bushy golden pothos in a plain white cylinder pot."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-white", 0.060, 0.062, 0.130); soil(0.112, 0.0575); B, S = Green(), Green(); pothos(B, S, 0.114, 0.055, 34, 0.215, 0.082, 5, spread=0.125)
    B.done("leaves", "leaf-pothos-green"); S.done("stalks", "stem-green")
