"""Bathroom hardware on trumpet-shaped posts, with a beaded tip where the bar passes. The wall is at y = back."""
from bathkit import *


def post(x, back, z, metal, side):
    L = back; p = turned("post", [(0.0268, 0), (0.0272, 0.0016), (0.0270, 0.0042), (0.0250, 0.0058), (0.0215, 0.0105), (0.0172, 0.0175), (0.0135, 0.0250), (0.0108, L - 0.0190), (0.0098, L - 0.0150), (0.0118, L - 0.0140), (0.0122, L - 0.0122), (0.0108, L - 0.0108), (0.0116, L - 0.0060), (0.0130, L), (0.0116, L + 0.0062), (0.0080, L + 0.0102), (0, L + 0.0118)], metal, segments=32, at=(x, back, z), toward=(0, -1, 0))
    tip = turned("tip", [(0.0100, 0.0070), (0.0122, 0.0100), (0.0122, 0.0122), (0.0086, 0.0136), (0.0080, 0.0150), (0.0106, 0.0168), (0.0114, 0.0194), (0.0104, 0.0220), (0.0074, 0.0236), (0.0064, 0.0248), (0.0078, 0.0266), (0.0080, 0.0288), (0.0060, 0.0312), (0.0028, 0.0326), (0, 0.0330)], metal, segments=22, at=(x, 0, z), toward=(side, 0, 0))
    ring = turned("ring", [(0.0100, -0.0135), (0.0118, -0.0125), (0.0118, -0.0100), (0.0100, -0.0088)], metal, segments=22, at=(x, 0, z), toward=(side, 0, 0)); return [p, tip, ring]


def rail(width, back, z, metal, r=0.0078):
    x = width / 2 - 0.033; out = [turned("bar", [(r, -x), (r, x)], metal, segments=20, at=(0, 0, z), toward=(1, 0, 0))]
    for s in (-1, 1): out += post(s * x, back, z, metal, s)
    return out
