"""Fresh vegetables for the left drawer: romaine, carrots, broccoli, cucumbers, and two peppers."""
from groceries import *


def build():
    P = lying(lettuce(1), (-0.115, 0.085, 0), 4) + lying(cucumber(2), (-0.150, 0.012, 0), 2) + lying(cucumber(5), (-0.146, -0.031, 0), -3, side=60) + standing(broccoli(3), (0.103, -0.004, 0), (12, -8, 0)) + standing(pepper("pepper-red", 1), (-0.095, -0.108, 0), (8, 6, 20)) + standing(pepper("pepper-yellow", 2), (-0.008, -0.112, 0), (-6, 9, 80))
    for i, (x, y, z, a) in enumerate(((0.128, -0.150, 0, 97), (0.095, -0.152, 0, 91), (0.062, -0.148, 0, 94), (0.112, -0.150, 0.0235, 93))): P += lying(carrot(20 + i, 0.115 + 0.006 * (i % 2), 0.0130), (x, y, z), a)
    together("vegetables", P, "dynamic")
