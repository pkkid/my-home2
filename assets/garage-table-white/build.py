"""White folding table with a plastic top on gray legs."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


def build():
    p = [box("top", (-0.61, -0.305, 0.695), (0.61, 0.305, 0.74), "plastic-white", 0.012)]; g = []
    for s in (-1, 1):
        x = s * 0.47; g += [pipe([(x, -0.25, 0.0), (x, -0.25, 0.60), (x, -0.25, 0.70)], 0.0125, "metal-paint-gray"), pipe([(x, 0.25, 0.0), (x, 0.25, 0.70)], 0.0125, "metal-paint-gray"), pipe([(x, -0.25, 0.22), (x, 0.25, 0.22)], 0.010, "metal-paint-gray"), pipe([(x, -0.25, 0.685), (x, 0.25, 0.685)], 0.0125, "metal-paint-gray"), pipe([(x, 0, 0.50), (s * 0.16, 0, 0.69)], 0.008, "metal-paint-gray"), pipe([(x, -0.25, 0.50), (x, 0.25, 0.50)], 0.009, "metal-paint-gray")]
        g += [place(lathe("foot", [(0, 0), (0.017, 0), (0.017, 0.03), (0, 0.031)], "rubber-black", segments=14, role="dynamic"), (x, y, 0)) for y in (-0.25, 0.25)]
    fuse("top", p); fuse("legs", g)
