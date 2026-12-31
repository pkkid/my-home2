"""Zamioculcas in a cream pot with a collar and a saucer."""
from bl.common import *
from potted import *


def build():
    saucer("stoneware-light", 0.078, 0.016); pot("stoneware-light", 0.062, 0.084, 0.108, z=0.006, lip=(0.020, 0.005)); soil(0.098, 0.078, 2); B, S = Green(), Green(); zz(B, S, 0.100, 0.072, 13, 0.375, 8)
    B.done("leaves", "leaf-zz"); S.done("stems", "stem-green")
