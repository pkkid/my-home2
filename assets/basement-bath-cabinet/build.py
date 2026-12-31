"""Small black cabinet with a white top, an open shelf and a door."""
from lowerkit import *
import bathkit as B


K = "paint-1f1d1c"


def build():
    p = [box("top", (-0.18, -0.15, 0.618), (0.18, 0.15, 0.640), "laminate-white" if (ROOT / "materials/laminate-white").exists() else "paint-e8e6e1", 0.002)]
    p += [box("s", (s * 0.168 - 0.008, -0.140, 0), (s * 0.168 + 0.008, 0.148, 0.618), K, 0.0015) for s in (-1, 1)] + [box("b", (-0.16, 0.138, 0.04), (0.16, 0.146, 0.618), K, 0), box("m", (-0.16, -0.136, 0.425), (0.16, 0.138, 0.441), K, 0.0012), box("l", (-0.16, -0.136, 0.045), (0.16, 0.138, 0.061), K, 0.0012), box("k", (-0.16, -0.12, 0), (0.16, -0.108, 0.045), K, 0.001), box("dark", (-0.16, -0.118, 0.061), (0.16, 0.138, 0.425), "plastic-black-matte", 0)]
    p.append(B.panel("door", 0.314, 0.358, [(0, 0, 0.001), (0, 0.016, 0.001), (0.0015, 0.018, 0.001), (0.040, 0.018, 0.001), (0.043, 0.012, 0.001), (0.06, 0.012, 0.001)], K, (0, -0.120, 0.243)))
    p.append(B.turned("knob", [(0.005, 0), (0.005, 0.010), (0.011, 0.015), (0.012, 0.020), (0, 0.025)], "metal-bronze-dark", 18, at=(0.135, -0.137, 0.34), toward=(0, -1, 0))); fuse("cabinet", p)
