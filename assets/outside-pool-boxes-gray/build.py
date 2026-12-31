"""Switch boxes of the pool pump and heater: three gray boxes side by side, joined by bent gray pipes, with a white pipe that comes down from the left."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


G, W = "enamel-gray-outdoor", "plastic-pvc-white"


def build():
    p = [plate("box 1", 0.16, 0.13, 0.085, G, 0.006, at=(-0.42, 0.0)), plate("lid 1", 0.168, 0.05, 0.006, G, 0.004, at=(-0.42, 0.046), y=0.085), plate("box 2", 0.16, 0.19, 0.095, G, 0.006, at=(-0.03, 0.07)), plate("lid 2", 0.170, 0.115, 0.010, G, 0.006, at=(-0.03, 0.105), y=0.093), box("handle", (0.05, -0.080, 0.05), (0.066, -0.045, 0.13), G, 0.004, role="dynamic"),
         plate("box 3", 0.21, 0.25, 0.110, G, 0.022, at=(0.43, 0.075), corner=6), plate("lid 3", 0.216, 0.256, 0.010, G, 0.024, at=(0.43, 0.075), y=0.108, corner=6), plate("flap", 0.10, 0.06, 0.008, G, 0.006, at=(0.43, 0.10), y=0.118), box("clip", (0.535, -0.070, 0.05), (0.550, -0.045, 0.10), "metal-aluminum-satin", 0.002, role="dynamic")]
    y = -0.045
    p.append(rod("white", elbow((-0.56, y, 0.52), (-0.56, y, -0.01), (-0.49, y, -0.01), 0.05), 0.0165, W, 14)); p += [rod("bend 1", bend([(-0.37, y, -0.06), (-0.36, y, -0.12), (-0.27, y, -0.19), (-0.13, y, -0.16), (-0.07, y, -0.07), (-0.065, y, -0.02)], 5), 0.013, G, 12), rod("bend 2", bend([(0.02, y, 0.0), (0.07, y, 0.005), (0.12, y, -0.06), (0.20, y, -0.145), (0.31, y, -0.13), (0.38, y, -0.09), (0.40, y, -0.045)], 5), 0.013, G, 12)]
    p += [rod("down 1", [(-0.45, y, -0.06), (-0.45, y, -0.50)], 0.0165, G, 14), rod("down 2", [(-0.02, y, -0.02), (-0.02, y, -0.50)], 0.013, G, 12)]
    for x, z, r in ((-0.45, -0.064, 0.022), (-0.37, -0.064, 0.018), (-0.065, -0.024, 0.018), (0.40, -0.049, 0.018), (-0.02, -0.024, 0.018)): p.append(place(turned("nut", [(r, 0.018), (r, 0), (r * 0.8, -0.004)], "metal-aluminum-satin", 6), (x, y, z), (0, 0, 1)))
    p += [box("strap", (x - 0.024, y - 0.018, z), (x + 0.024, 0, z + 0.014), "metal-aluminum-satin", 0.002, role="dynamic") for x, z in ((-0.45, -0.30), (-0.02, -0.34), (-0.56, 0.30))]
    settle([fuse("boxes", p)])
