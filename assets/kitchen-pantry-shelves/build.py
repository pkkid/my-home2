"""Five white shelves from wall to wall in the pantry, on cleats. Origin: on the back wall of the pantry, in the middle, at floor height."""
from bl.common import *
W, M = 0.5765, "paint-trim-white"


def build():
    P = []
    for z in (0.42, 0.78, 1.12, 1.45, 1.78):
        P.append(box("shelf", (-W, -0.340, z - 0.019), (W, 0, z), M, bevel=0.0015)); P.append(box("cleat", (-W, -0.018, z - 0.060), (W, 0, z - 0.019), M, bevel=0.001))
        for s in (-1, 1): P.append(box("cleat", (min(s * W, s * (W - 0.018)), -0.330, z - 0.060), (max(s * W, s * (W - 0.018)), -0.018, z - 0.019), M, bevel=0.001))
    for o in P: world_uv(o)
    join("shelves", P)
