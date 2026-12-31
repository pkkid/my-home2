"""Dense pothos in a big white pot with carved bands and a bare brown rim. Its back (+y) is flatter, because it stands against a wall."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-white-carved", 0.138, 0.158, 0.300, wall=0.009, segments=64, role="shell"); turned("rim", [(0.1575, 0.297), (0.1590, 0.299), (0.1615, 0.345), (0.1605, 0.349), (0.1575, 0.350), (0.1535, 0.349), (0.1520, 0.345), (0.1490, 0.290)], "terracotta-brown", segments=64, angle=40); soil(0.325, 0.150, 11, role="shell"); B, S = Green(), Green(); pothos(B, S, 0.327, 0.135, 78, 0.300, 0.112, 31, spread=0.245, low=0.06, back=0.205)
    for k, (a, l) in enumerate(((0.4, 0.20), (3.4, 0.26), (5.2, 0.17))): c, s = math.cos(a), math.sin(a); vine(B, S, [(c * 0.09, s * 0.09, 0.33), (c * 0.15, s * 0.15, 0.385), (c * 0.195, s * 0.195, 0.34), (c * 0.21, s * 0.21, 0.34 - l * 0.5), (c * 0.225, s * 0.225, 0.34 - l)], 0.090, 70 + k)
    B.done("leaves", "leaf-pothos-green", role="shell"); S.done("stalks", "stem-green", role="shell")
