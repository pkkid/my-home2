"""Big pothos in a black pot with raised diamonds. Stands on the water dispenser, its flatter back (+y) to the wall."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-black-dimple", 0.066, 0.108, 0.190, wall=0.007, belly=0.012, segments=56); soil(0.166, 0.100, 3); B, S = Green(), Green(); pothos(B, S, 0.168, 0.095, 62, 0.315, 0.112, 11, spread=0.215, low=0.02, back=0.215)
    B.done("leaves", "leaf-pothos-green"); S.done("stalks", "stem-green")
