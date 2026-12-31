"""Outlet of the gas fireplace in the chimney wall: a beige plate with slots and a deep square hood that stands off it."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "enamel-putty-outdoor"


def build():
    p = [plate("plate", 0.36, 0.36, 0.020, M, 0.006)]
    for k in range(9): z = -0.140 + 0.035 * k; p.append(box("slot", (-0.150, -0.0225, z - 0.006), (0.150, -0.0195, z + 0.006), "plastic-black-matte", 0, role="dynamic")); p.append(box("lip", (-0.152, -0.028, z + 0.006), (0.152, -0.019, z + 0.0085), M, 0.0008, role="dynamic"))
    p.append(place(turned("neck", [(0.080, 0), (0.080, 0.12)], "metal-aluminum-satin", 32), (0, -0.02, 0), (0, -1, 0))); p.append(plate("shield", 0.24, 0.24, 0.012, M, 0.005, y=0.075)); p.append(plate("hood", 0.21, 0.21, 0.115, M, 0.008, y=0.125)); p += [box("leg", (sx * 0.085, -0.13, sz * 0.085), (sx * 0.095, -0.02, sz * 0.095), M, 0.001, role="dynamic") for sx in (-1, 1) for sz in (-1, 1)]
    for sx in (-1, 1):
        for sz in (-1, 1): p += screw((sx * 0.165, -0.020, sz * 0.165), (0, -1, 0), 0.005, "metal-aluminum-satin")
    settle([fuse("vent", p)])
