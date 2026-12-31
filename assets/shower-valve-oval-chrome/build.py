"""Tub and shower handle: a large thin oval plate, a round stepped hub, and one short lever that points down when the water is off. Wall at y=0.03, z=0 is the lowest edge of the plate."""
from bl.common import *
from bathkit import *

C = "metal-chrome-polished"; A, B = 0.155, 0.095


def build():
    P = [(0.0, 0.0), (0.0, 0.0030), (0.0012, 0.0052), (0.0040, 0.0068), (0.0100, 0.0082), (0.030, 0.0105), (0.060, 0.0125), (0.066, 0.0128)]; plate = loft("plate", [[(x, -o, z + B) for x, z in oval(A - i, B - i * 0.93, 64)] for i, o in P], "metal-chrome-brushed", last=True, role="dynamic", angle=40)
    if sum(p.normal.y * p.area for p in plate.data.polygons) > 0: plate.data.flip_normals()
    smooth(plate, 40); hub = turned("hub", [(0.0440, 0.010), (0.0440, 0.0150), (0.0428, 0.0172), (0.0400, 0.0180), (0.0355, 0.0180), (0.0345, 0.0192), (0.0345, 0.0250), (0.0330, 0.0270), (0.0290, 0.0276)], C, segments=48, at=(0, 0, B), toward=(0, -1, 0)); screws = [turned("screw", [(0.0052, 0.0068), (0.0052, 0.0098), (0.0036, 0.0112), (0, 0.0116)], C, segments=14, at=(s * 0.118, 0, B), toward=(0, -1, 0)) for s in (-1, 1)]
    fuse("body", [plate, hub] + screws, "dynamic"); grip = turned("grip", [(0.0285, 0.0270), (0.0280, 0.0330), (0.0250, 0.0420), (0.0215, 0.0480), (0.0185, 0.0520), (0.0120, 0.0550), (0, 0.0560)], C, segments=40, at=(0, 0, B), toward=(0, -1, 0))
    line = [(0, 0.006), (0, -0.010), (0, -0.026), (0, -0.040), (0, -0.052), (0, -0.0585), (0, -0.0610)]; arm = sweep("arm", [(0, -0.0430 - 0.05 * min(0.02, -b if b < 0 else 0) , B + b) for _, b in line], [oval(p, q, 16, p=2.6) for p, q in ((0.0100, 0.0070), (0.0130, 0.0080), (0.0112, 0.0070), (0.0098, 0.0056), (0.0098, 0.0044), (0.0086, 0.0034), (0.0050, 0.0020))], C, side=(1, 0, 0), angle=60)
    pivot(fuse("lever", [grip, arm], "dynamic"), (0, 0, B))
    shift(y=0.030)
