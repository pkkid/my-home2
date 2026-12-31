"""White two-inch blind for the wide window, raised."""
from lowerkit import *


from bl.covers import slats


def build():
    """Two-inch slats on cords behind a head rail and a valance. Down, the slats are tilted and let thin stripes of sun through."""
    W = "vinyl-white"; X = 0.80; parts = [board("rail", (-X + 0.006, -0.016, 0.078), (X - 0.006, 0.0275, 0.1245), W, "x", 0.0015, 1)]
    prof = [(-0.0200, 0.0745), (-0.0262, 0.0745), (-0.0274, 0.0765), (-0.0274, 0.0860), (-0.0255, 0.0885), (-0.0255, 0.1110), (-0.0274, 0.1135), (-0.0274, 0.1235), (-0.0262, 0.1250), (-0.0200, 0.1250)]
    parts.append(loft("valance", [[(x, y, z) for y, z in prof] for x in (-X, X)], W, angle=25)); fuse("rails", parts); slats(1.6, 1.15, W, "fabric-canvas-white")
