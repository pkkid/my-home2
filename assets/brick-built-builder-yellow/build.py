"""The little one-eyed robot with the hard hat: a box for a body, big ribbed belts over yellow wheels, wooden side plates. The print on its box is left out."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit(); Y, B = "yellow", "blue"
    k.box(-31, 31, -26, 34, 38, 98, "tan", 0.8); k.box(-30, 30, -58, 36, 32, 38, "cream"); k.box(-27, 27, -50, 34, 16, 32, B)
    for s in (-1, 1): k.box(s * 31.2 - 0.6, s * 31.2 + 0.6, -23, 33, 40, 96, "navy", 0.1); k.box(s * 31.8 - 0.4, s * 31.8 + 0.4, -20, 30, 74, 92, "red", 0.1); k.box(s * 32.2 - 0.3, s * 32.2 + 0.3, -16, 26, 80, 86, "white", 0.1)
    for q in range(6): k.box(8 + q * 3.6, 8.5 + q * 3.6, -26.3, -25.9, 44, 80, "cream", 0.05); k.box(8, 28, -26.3, -25.9, 47 + q * 6, 47.5 + q * 6, "cream", 0.05)
    k.box(-15, -6, -57, -49, 38, 40, "black"); k.box(-13, -8, -55, -51, 39, 42, "red")
    k.rod((-3, -26, 72), (-3, -30, 72), 16, "white", 30); k.rod((-1, -29.9, 69), (-1, -31.4, 69), 8.6, "black", 24); k.rod((2, -31.3, 72.4), (2, -31.9, 72.4), 2, "white", 10)
    for s in (-1, 1):
        wheels = [(-44, 17, 14), (40, 17, 14), (4, 60, 12)]; k.belt(wheels, s * 52 - 11, s * 52 + 11, B, 6, 2.6, 1.8)
        for y, z, r in wheels:
            k.rod((s * 42.5, y, z), (s * 61.5, y, z), r - 0.4, Y, 22); k.rod((s * 33, y, z), (s * 43, y, z), 4, Y, 12)
            for q in range(6): t = q * math.pi / 3; k.rod((s * 61, y + (r - 4) * math.cos(t), z + (r - 4) * math.sin(t)), (s * 61.9, y + (r - 4) * math.cos(t), z + (r - 4) * math.sin(t)), 2, "dark-tan", 8)
        with k.at(s * 64, -2, 0, rz=90): k.plate([(-46, 8), (44, 8), (49, 15), (44, 25), (14, 63), (6, 69), (-2, 64), (-46, 26), (-51, 16)], -1.6, 1.6, "tan", 0.4)
        k.rod((s * 62, 2, 30), (s * 69.5, 2, 30), 4, "white", 14)
    # the hard hat: a brim, a long dome, three ridges, and a loop on top
    with k.at(0, 0, 97, rx=5):
        k.turn([(38, -1), (50, -2.4), (51, -1.4), (50, 0.2), (42.6, 3.4)], Y, 40); k.slab([(-26, -40), (26, -40), (20, -56), (8, -60), (-8, -60), (-20, -56)], -3, 0, Y, 1.4)
        with k.at(0, 0, 3): k.dome(42.6, Y, 41, 36, 8)
        for x in (-13, 0, 13):
            for q in range(9):
                t = math.radians(-60 + q * 15); f = math.sqrt(max(0.1, 1 - (x / 42.6) ** 2)); 
                with k.at(x, 42.6 * f * math.sin(t), 3 + 41 * f * math.cos(t), rx=-math.degrees(t)): k.box(-2.8 - (x == 0) * 1.2, 2.8 + (x == 0) * 1.2, -5.8, 5.8, -3, 1.6, Y, 0.5)
        P = [(6 * math.cos(t), 0, 47 + 9 * math.sin(t)) for t in (math.radians(-60 + 300 * q / 11) for q in range(12))]
        for a, b in zip(P, P[1:]): k.rod(a, b, 1.2, Y, 8)
    center([k.done()])
