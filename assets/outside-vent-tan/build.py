"""Square wall vent in the tan of the siding: a flat plate, a raised frame, and four slats that lean out."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "enamel-putty-outdoor"


def build():
    p = [plate("plate", 0.20, 0.20, 0.014, M, 0.004), box("dark", (-0.075, -0.016, -0.075), (0.075, -0.013, 0.075), "plastic-black-matte", 0, role="dynamic")]
    for s in (-1, 1): p.append(box("side", (s * 0.075, -0.050, -0.082), (s * 0.084, -0.010, 0.082), M, 0.002, role="dynamic"))
    p.append(box("top", (-0.084, -0.055, 0.075), (0.084, -0.010, 0.084), M, 0.002, role="dynamic")); p.append(box("bottom", (-0.084, -0.040, -0.084), (0.084, -0.010, -0.077), M, 0.002, role="dynamic"))
    for k in range(4): z = 0.072 - 0.037 * k; p.append(extrude("slat", [(-0.014, z), (-0.047, z - 0.030), (-0.047, z - 0.034), (-0.014, z - 0.004)], 0.152, M, axis="x", at=-0.076, role="dynamic"))
    settle([fuse("vent", p)])
