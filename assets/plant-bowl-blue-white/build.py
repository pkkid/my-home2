"""A low bushy plant with heart-shaped leaves in a blue and white porcelain bowl with a lotus pattern."""
from bl.common import *
from potted import *


def build():
    side = [(0.0, 0.0035), (0.046, 0.0035), (0.0485, 0.0004), (0.0520, 0.0004), (0.0535, 0.0050), (0.0590, 0.0100), (0.0720, 0.0210), (0.0820, 0.0350), (0.0865, 0.0500), (0.0855, 0.0650), (0.0815, 0.0760), (0.0810, 0.0790), (0.0850, 0.0830), (0.0862, 0.0850), (0.0852, 0.0868), (0.0820, 0.0864), (0.0775, 0.0800), (0.0770, 0.0700)]
    o = turned("bowl", side, "porcelain-lotus-blue", segments=60, angle=40, role="dynamic"); uv = o.data.uv_layers["UVMap"]; s = [0]
    for a, b in zip(side, side[1:]): s.append(s[-1] + math.dist(a, b))
    lo, hi = s[4] / 0.150, s[14] / 0.150                       # the painted bands fit the side exactly: foot to rim is one height of the picture
    for l in uv.data: v = (l.uv[1] - lo) / (hi - lo); l.uv = (l.uv[0], min(max(0.055 + v * 0.865, 0.004), 0.996))
    soil(0.071, 0.0785, 6); B, S = Green(), Green(); pothos(B, S, 0.072, 0.060, 24, 0.115, 0.066, 33, spread=0.105, low=0.30); B.done("leaves", "leaf-pothos-green"); S.done("stalks", "stem-green")
