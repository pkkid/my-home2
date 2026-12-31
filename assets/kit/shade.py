"""A cellular shade that comes down: a head rail that stays, and pressed honeycomb cells with a bottom rail that hang from it. W: width. drop: how far the bottom rail comes down."""
import sys
from bl.common import *
from bl.covers import cellular
from famkit import *


def shade(W, drop, cloth, plastic):
    x = W / 2; z1 = 0.1160; sec = [(-0.0155, z1), (-0.0190, z1 + 0.004), (-0.0190, 0.146), (-0.0165, 0.150), (0.0165, 0.150), (0.0190, 0.146), (0.0190, z1 + 0.004), (0.0155, z1)]; rail = loft("rail", [[(a, y, z) for y, z in sec] for a in (-x + 0.003, x - 0.003)], plastic, angle=40); world_uv(rail)
    fuse("head", [rail] + [box("cap", (s * x, -0.0200, z1 - 0.0008), (s * (x - 0.0032), 0.0200, 0.1500), plastic, bevel=0.0012) for s in (-1, 1)]); cellular(W, drop, cloth, plastic)
