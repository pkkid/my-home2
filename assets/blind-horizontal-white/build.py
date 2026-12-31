"""Two-inch blind: a head rail behind a valance that stay, and cream slats on cords. Down, the slats are tilted, so that thin stripes of sun come through between them."""
from bl.common import *
from tablekit import *
from bl.covers import slats


def build():
    W = "plastic-cream"; X = 0.85; parts = [board("rail", (-X + 0.006, -0.016, 0.078), (X - 0.006, 0.0275, 0.1245), W, "x", 1, bevel=0.0015)]
    prof = [(-0.0200, 0.0745), (-0.0262, 0.0745), (-0.0274, 0.0765), (-0.0274, 0.0860), (-0.0255, 0.0885), (-0.0255, 0.1110), (-0.0274, 0.1135), (-0.0274, 0.1235), (-0.0262, 0.1250), (-0.0200, 0.1250)]
    parts.append(loft("valance", [[(x, y, z) for y, z in prof] for x in (-X, X)], W, angle=25)); fuse("rails", parts)
    slats(1.7, 1.30, W, "fabric-canvas-white")
